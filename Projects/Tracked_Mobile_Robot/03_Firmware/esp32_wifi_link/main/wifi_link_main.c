#include <stdlib.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "driver/uart.h"

#include "esp_event.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_random.h"
#include "esp_rom_crc.h"
#include "mbedtls/base64.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "nvs_flash.h"

#include "wifi_link_config.h"
#include "wifi_control_executor.h"

#if WIFI_LINK_USE_AP != 0 && WIFI_LINK_USE_AP != 1
#error "WIFI_LINK_USE_AP must be 0 or 1"
#endif

#if !CONFIG_HTTPD_WS_SUPPORT
#error "Enable HTTPD_WS_SUPPORT in menuconfig"
#endif

#if WIFI_LINK_USE_AP
#define WIFI_LINK_MODE_NAME "AP"
#else
#define WIFI_LINK_MODE_NAME "STA"
static unsigned s_retry_count;
#endif

#define STATUS_JSON_SIZE 1024U
/* 0: normal image; 1: partial CMD; 2: ARM without LF; 3: CMD_TIMEOUT / NOT_ARMED.
 * Test images reject normal PING/ARM/CMD for the entire boot.
 * One manual POST per boot; never inject automatically at startup. */
#define WIFI_UART_PARTIAL_TEST_MODE 0U
/* 1: 공중 고정, 실제 듀티 시험 전용. 0: 기존 조종 화면과 UART 처리. */
#define TMR_ESP_DUTY_BENCH_ENABLED 1U
#if TMR_ESP_DUTY_BENCH_ENABLED != 0U && TMR_ESP_DUTY_BENCH_ENABLED != 1U
#error "Select 0 or 1 for the duty preview"
#endif
#if TMR_ESP_DUTY_BENCH_ENABLED && WIFI_UART_PARTIAL_TEST_MODE != 0U
#error "Preview and partial UART/watchdog diagnostics cannot share UART1"
#endif
#if WIFI_UART_PARTIAL_TEST_MODE > 3U
#error "WIFI_UART_PARTIAL_TEST_MODE must be 0, 1, 2 or 3"
#endif
#if WIFI_UART_PARTIAL_TEST_MODE == 3U
#define WIFI_UART_PARTIAL_TEST_BANNER \
    "<p><strong>AC-S06 시간초과 시험 이미지</strong> · 제어 IDLE과 별도로 시험 UART 동작 · 일반 PING/ARM/CMD 비활성 · 수동 DISARM 가능</p>"
#elif WIFI_UART_PARTIAL_TEST_MODE != 0U
#define WIFI_UART_PARTIAL_TEST_BANNER \
    "<p><strong>UART 부분 명령 시험 이미지</strong> · 일반 PING/ARM/CMD 비활성 · 수동 DISARM 가능</p>"
#else
#define WIFI_UART_PARTIAL_TEST_BANNER ""
#endif

static esp_err_t wifi_uart_test_post(httpd_req_t *req);
static void wifi_uart_test_cancel_locked(void);

#define WS_MAX_CLIENTS 4U
#define WS_PERIOD_MS 50U
#define CONTROL_PUMP_MS 20U
#define STM_TEL_STALE_MS 500U

static const char *TAG = "wifi_link";
static httpd_handle_t s_server;
static esp_netif_t *s_netif;
static uint32_t s_boot_id;
static SemaphoreHandle_t s_server_lock;
static atomic_bool s_ws_work_pending = ATOMIC_VAR_INIT(false);

typedef struct {
    uint32_t t_ms;
    char state[16];
    char reason[32];
    uint32_t command_age_ms;
    uint32_t last_seq;
    int32_t vx_mmps;
    int32_t w_mradps;
    int32_t left_pwm;
    int32_t right_pwm;
    int32_t left_cps;
    int32_t right_cps;
    bool encoder_valid;
    uint32_t encoder_t_ms;
    int64_t left_count;
    int64_t right_count;
    bool encoder_arm_valid;
    uint32_t encoder_arm_seq;
    uint32_t batt_mv;
    uint32_t drop;
    uint32_t err;

    uint64_t rx_ms;
    bool valid;
} stm_telemetry_t;

static SemaphoreHandle_t s_stm_lock;
static stm_telemetry_t s_stm_telemetry;

#define STM_GYRO_STALE_MS 250U
typedef struct {
    uint32_t rx_ms;
    uint32_t seq;
    int32_t x;
    int32_t y;
    int32_t z;
    uint64_t received_ms;
    bool valid;
} stm_gyro_t;

static stm_gyro_t s_stm_gyro;
static uint32_t s_stm_tel_count;
/* RX task publishes a static string; s_stm_lock protects the pointer. */
static const char *s_stm_startup_status = "SETTLE";

/* WS 사용자 요청의 제한값 */
#define WIFI_COMMAND_QUEUE_LENGTH 1U
#define WIFI_COMMAND_MAX_FRAME_SIZE 128U
#define WIFI_COMMAND_RESPONSE_MS 500U
#define WIFI_COMMAND_MIN_INTERVAL_MS 500U
#define WIFI_COMMAND_RESULT_QUEUE_LENGTH WS_MAX_CLIENTS

typedef enum {
    WIFI_COMMAND_PING,
    WIFI_COMMAND_DISARM,
    WIFI_COMMAND_ARM,
    WIFI_COMMAND_CMD
} wifi_command_type_t;

typedef struct {
    wifi_command_type_t type;

    /* 브라우저 요청과 결과를 연결하는 번호. UART seq와 다르다. */
    uint32_t request_id;

    /* 브라우저가 마지막으로 확인한 ESP 부팅 식별값. */
    uint32_t expected_boot_id;

    /* 요청한 WebSocket 연결의 식별값. */
    uint32_t ws_session_id;

    /* 오래된 대기 요청을 실행하기 않기 위한 ESP 접수 시각. */
    uint64_t accepted_ms;
    wifi_control_request_t control;
} wifi_command_request_t;

/* HTTP 태스크가 넣고 UART 태스크가 꺼낸다. */
static QueueHandle_t s_wifi_command_queue;

/* UART 태스크가 넣고 HTTP 태스크가 꺼내는 완료 결과. */
typedef struct {
    wifi_command_request_t request;
    uint32_t seq;
    uint32_t control_id;
    char status[24];
} wifi_command_result_t;

static QueueHandle_t s_wifi_command_result_queue;

/* 숫자를 읽고 cursor를 숫자 바로 다음 위치로 이동한다. */
static bool wifi_command_parse_u32(const char **cursor, uint32_t *out)
{
    const char *pos = *cursor;

    if (*pos < '0' || *pos > '9') {
        return false;
    }

    uint32_t value = 0U;

    while (*pos >= '0' && *pos <= '9') {
        const uint32_t digit = (uint32_t)(*pos - '0');

        if (value > (UINT32_MAX - digit) / 10U) {
            return false;
        }

        value = value * 10U + digit;
        ++pos;
    }

    *cursor = pos;
    *out = value;
    return true;
}

/* 허용한 명령과 정확한 필드 형식만 요청 구조체로 변환한다. */
static bool wifi_command_parse(
    const char *text, size_t length,
    wifi_command_request_t *out)
{
    if (text == NULL || out == NULL || length == 0U ||
        length > WIFI_COMMAND_MAX_FRAME_SIZE) {
        return false;
    }

    /* 공백, 줄바꿈, 중간 NUL, 비ASCII 문자를 거부한다. */
    for (size_t i = 0U; i < length; ++i) {
        const uint8_t byte = (uint8_t)text[i];

        if (byte < 0x21U || byte > 0x7eU) {
            return false;
        }
    }

    char buffer[WIFI_COMMAND_MAX_FRAME_SIZE + 1U];
    memcpy(buffer, text, length);
    buffer[length] = '\0';

    wifi_command_request_t parsed = {0};
    const char *cursor = buffer;

    if (strncmp(cursor, "PING,", 5U) == 0) {
        parsed.type = WIFI_COMMAND_PING;
        cursor += 5U;
    } else if (strncmp(cursor, "DISARM,", 7U) == 0) {
        parsed.type = WIFI_COMMAND_DISARM;
        cursor += 7U;
    } else {
        return false;
    }

    if (strncmp(cursor, "boot_id=", 8U) != 0) {
        return false;
    }
    cursor += 8U;

    if (!wifi_command_parse_u32(&cursor, &parsed.expected_boot_id)) {
        return false;
    }

    if (strncmp(cursor, ",request_id=", 12U) != 0) {
        return false;
    }
    cursor += 12U;

    if (!wifi_command_parse_u32(&cursor, &parsed.request_id) ||
        parsed.request_id == 0U || *cursor != '\0') {
        return false;
    }

    *out = parsed;
    return true;
}

#if TMR_ESP_DUTY_BENCH_ENABLED
static const char PAGE[] =
    "<!doctype html>\n"
    "<html lang=\"ko\">\n"
    "<meta charset=\"utf-8\">\n"
    "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
    "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'\">\n"
    "<title>TMR · 저속 출력과 속도 보정</title>\n"
    "<style>\n"
    "*{box-sizing:border-box}body{margin:0;background:#eff3f6;color:#172e42;font:16px/1.5 system-ui,sans-serif;word-break:keep-all}\n"
    "main{width:min(94%,860px);margin:5vh auto}header,.row,footer{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}\n"
    "header{font-size:13px;letter-spacing:.06em;font-weight:700;color:#006e62}\n"
    "h1{font-size:clamp(24px,4vw,32px);letter-spacing:-.04em;line-height:1.3;margin:24px 0 6px}\n"
    "p{margin:0 0 20px;color:#496076}fieldset,article{margin:0;border:0;border-radius:18px;padding:24px;min-width:0}\n"
    "fieldset{background:white}section{display:grid;grid-template-columns:1.2fr 1fr;gap:14px}\n"
    "label{display:block;font-weight:650;font-size:14px}input,select,button{color:inherit;font:inherit;border:1px solid #b6c7d4;border-radius:9px;background:#fff;padding:11px}\n"
    "input,select{display:block;margin:6px 0 17px;width:100%;min-width:0}\n"
    ".row label{flex:1;min-width:65px}#plan{font-size:14px;min-height:44px;color:#186c64}button{cursor:pointer;font-weight:700}\n"
    "button:disabled{opacity:.47;cursor:default}#arm{background:#056f62;color:white;border:0;flex:1}#stop{color:#983d1f}\n"
    "article{background:#102c40;color:#f1f6f9;display:flex;flex-direction:column}#phase{font-weight:700;color:#81e7cf;font-size:15px}\n"
    "#value{letter-spacing:-.03em;display:block;font-size:46px;font-weight:700;font-variant-numeric:tabular-nums}\n"
    "#hint{min-height:60px;color:#ecf5fd;margin:16px 0}small,footer{color:#50697c;font-size:13px}\n"
    "article small{color:#c2d3df}article .row{border-top:1px solid #476071;padding-top:15px;margin-top:auto}\n"
    "#pwm{font-weight:650;font-variant-numeric:tabular-nums}footer{margin-top:17px}\n"
    "@media(max-width:680px){section{grid-template-columns:1fr}main{margin:20px auto}article,fieldset{padding:17px}#hint{min-height:0}}\n"
    "[hidden]{display:none!important}\n"
    "#compare{font-weight:700}\n"
    "</style>\n"
    "<main>\n"
    "<header><span>TMR　/　SENSOR-LINK 114</span><span id=\"source\">모터 구동 · 공중 고정 전용</span></header>\n"
    "<h1>저속 출력과 속도 보정</h1>\n"
    "<p>궤도를 띄우고 S0에 손이 닿을 때만 사용해. 12% 전진 측정과 속도 제어 시험은 출발 포함 5초야. 9% 방향 시험은 1초, 기존 듀티 시험은 단계당 1초야. 키를 놓으면 시험이 끝나.</p>\n"
    "<section>\n"
    "<div>\n"
    "<fieldset id=\"form\">\n"
    "<label>시험 종류<select id=\"test\" autocomplete=\"off\">\n"
    "<option value=\"duty\">기존 듀티 시험</option>\n"
    "<option value=\"pair\">양쪽 방향 시험 · 9% · 1초</option>\n"
    "<option value=\"forward12\">양쪽 전진 측정 · 12% · 5초</option>\n"
    "<option value=\"speed\">속도 제어 비교 · 양쪽</option>\n"
    "<option value=\"split\">좌우 독립 PI · 우 320 CPS · 전진 W · 5초</option>\n"
    "<option value=\"split280\">좌우 독립 PI · 우 280 CPS · 전진 W · 5초</option>\n"
    "<option value=\"split230\">좌우 독립 PI · 우 230 CPS · 전진 W · 5초</option>\n"
    "<option value=\"room\">ROOM-02 · 좌우 가변 PI · 전진 W · 5초</option></select></label>\n"
    "<label id=\"pairFields\" hidden>양쪽 방향<select id=\"tracks\" autocomplete=\"off\">\n"
    "<option value=\"\">선택</option><option value=\"FF\">전진 · W</option>\n"
    "<option value=\"RR\">후진 · S</option><option value=\"RF\">제자리 좌회전 · A</option>\n"
    "<option value=\"FR\">제자리 우회전 · D</option></select></label>\n"
    "<div id=\"speedFields\" hidden>\n"
    "<label>속도 보정<select id=\"ctl\" autocomplete=\"off\">\n"
    "<option value=\"\">선택</option><option value=\"OFF\">OFF · 기본 출력</option>\n"
    "<option value=\"P\">P · 현재 오차</option><option value=\"PI\">PI · 현재 오차와 누적 오차</option>\n"
    "</select></label>\n"
    "<label>양쪽 목표 속도 (CPS)<select id=\"goal\" autocomplete=\"off\">\n"
    "<option value=\"\">선택</option><option>280</option><option>300</option><option>320</option>\n"
    "<option value=\"500\" disabled>500 · 전진 PI 전용</option>\n"
    "</select></label>\n"
    "</div>\n"
    "<label>구동할 궤도<select id=\"target\" autocomplete=\"off\"><option value=\"\">선택</option><option value=\"1\">왼쪽만</option><option value=\"2\">오른쪽만</option><option value=\"0\">양쪽</option></select></label>\n"
    "<label>시험 방식<select id=\"mode\"><option value=\"UP\">연속 · 1초마다 증가</option><option value=\"DOWN\">연속 · 1초마다 감소</option><option value=\"RESTART\">단계별 · 1초 구동 후 정지하고 증가</option><option value=\"RDOWN\">단계별 · 1초 구동 후 정지하고 감소</option><option value=\"SEEK\">후진 탐색 · 연속 증가 40 → 100‰</option><option value=\"SSTEP\">후진 탐색 · 정지 후 증가 40 → 100‰</option></select></label>\n"
    "<label>방향<select id=\"dir\"><option value=\"F\">전진 · W</option><option value=\"R\">후진 · S</option></select></label>\n"
    "<div class=\"row\">\n"
    "<label>최솟값 ‰<input id=\"lo\" type=\"number\" min=\"1\" max=\"100\" value=\"1\"></label>\n"
    "<label>최댓값 ‰<input id=\"hi\" type=\"number\" min=\"1\" max=\"100\" value=\"100\"></label>\n"
    "<label>간격 ‰<input id=\"step\" type=\"number\" min=\"1\" max=\"1000\" value=\"1\"></label>\n"
    "</div>\n"
    "<div id=\"plan\"></div>\n"
    "<small id=\"seekNote\" hidden>한쪽만 · 후진 S · 1초에 1‰ 증가. 출발하지 않아도 다음 단계로 넘어가. 걸림이나 이상이 보이면 즉시 키를 놓아 줘.</small>\n"
    "</fieldset>\n"
    "<div class=\"row\" style=\"margin-top:12px\"><button id=\"arm\" disabled>구동 시험 준비</button><button id=\"stop\" disabled>해제 · Space</button></div>\n"
    "</div>\n"
    "<article aria-live=\"polite\">\n"
    "<div id=\"phase\">상태 대기</div><div id=\"hint\">새 상태를 기다리고 있어.</div>\n"
    "<div id=\"comparison\" hidden><small>보정 / 목표 속도 / 수신 기록</small>\n"
    "<div id=\"compare\">보고 대기</div></div><small>전환 순번</small><div id=\"counter\">0</div><small id=\"stepTitle\">요청 듀티</small><div id=\"next\">—</div><small id=\"valueTitle\">완료한 첫 단계</small><output id=\"value\">—</output>\n"
    "<div id=\"seekLog\" hidden><small id=\"seekCount\"></small><div id=\"missList\"></div></div>\n"
    "<div class=\"row\"><small>좌 / 우 CPS</small><span id=\"speed\">— / —</span></div><div class=\"row\"><small>좌 / 우 PWM</small><span id=\"pwm\">— / —</span></div>\n"
    "<button id=\"again\" type=\"button\" hidden>다음 시험 준비 화면</button></article>\n"
    "</section>\n"
    "<footer><span>1‰ = 0.1%　·　100‰ = 10%　·　후진은 음수로 표시해.</span></footer>\n"
    "</main>\n"
    "<script>\n"
    "'use strict';\n"
    "const $ = id => document.getElementById(id);\n"
    "const forward12Tag='F5';\n"
    "function splitPlan(){\n"
    "  switch($('test').value){\n"
    "    case 'split':return {ctl:'PI_PAIR',floor:320};\n"
    "    case 'split280':return {ctl:'PI_R280',floor:280};\n"
    "    case 'split230':return {ctl:'PI_R230',floor:230};\n"
    "    case 'room':return {ctl:'PI_ROOM',room:true};\n"
    "    default:return null;\n"
    "  }\n"
    "}\n"
    "function plan(){\n"
    "  const split=splitPlan();\n"
    "  if(split){\n"
    "    return {...split,goal:500,key:'W',d:'F',value:90,lo:90,hi:90,step:1,\n"
    "            m:'DOWN',target:0,down:true,restart:false,seek:false};\n"
    "  }\n"
    "  if($('test').value==='forward12'){\n"
    "    return {tracks:forward12Tag,key:'W',d:'F',value:120,other:120,lo:120,hi:120,step:1,\n"
    "            m:'DOWN',target:0,down:true,restart:false,seek:false};\n"
    "  }\n"
    "  if($('test').value==='pair'){\n"
    "    const tracks=$('tracks').value;\n"
    "    if(!['FF','RR','RF','FR'].includes(tracks))return null;\n"
    "    const duty=ch=>ch==='F'?90:-90;\n"
    "    return {tracks,key:({FF:'W',RR:'S',RF:'A',FR:'D'})[tracks],d:tracks[0],\n"
    "            value:duty(tracks[0]),other:duty(tracks[1]),lo:90,hi:90,step:1,\n"
    "            m:'DOWN',target:0,down:true,restart:false,seek:false};\n"
    "  }\n"
    "  if($('test').value==='speed'){\n"
    "    const ctl=$('ctl').value, goal=$('goal').value, d=$('dir').value;\n"
    "    const pi500=goal==='500' && ctl==='PI' && d==='F';\n"
    "    if(!['OFF','P','PI'].includes(ctl) || (!pi500 && !['280','300','320'].includes(goal)) ||\n"
    "       !['F','R'].includes(d))return null;\n"
    "    const sign=d==='F'?1:-1;\n"
    "    const start=d==='F' && (goal==='300' || goal==='320' || pi500) ? 90 : 70;\n"
    "    return {ctl,goal:sign*Number(goal),d,lo:start,hi:start,step:1,m:'DOWN',\n"
    "            target:0,down:true,restart:false,seek:false,key:d==='F'?'W':'S',value:sign*start};\n"
    "  }\n"
    "  if($('test').value!=='duty')return null;\n"
    "  const [lo,hi,step]=['lo','hi','step'].map(id=>/^[1-9]\\d{0,3}$/.test($(id).value)?Number($(id).value):0);\n"
    "  const m=$('mode').value, d=$('dir').value, side=$('target').value;\n"
    "  if(!['0','1','2'].includes(side))return null;\n"
    "  const down=m==='DOWN' || m==='RDOWN';\n"
    "  const seek=m==='SEEK' || m==='SSTEP';\n"
    "  const restart=m==='RESTART' || m==='RDOWN' || m==='SSTEP';\n"
    "  if(seek && (side==='0' || d!=='R' || lo!==40 || hi!==100 || step!==1))return null;\n"
    "  if(!lo || !step || lo>hi || hi>100 || step>1000 || (hi-lo)%step ||\n"
    "     !['UP','DOWN','RESTART','RDOWN','SEEK','SSTEP'].includes(m) || !['F','R'].includes(d)) return null;\n"
    "  return {lo,hi,step,m,d,target:Number(side),down,restart,seek,key:d==='F'?'W':'S',value:(d==='F'?1:-1)*(down?hi:lo)};\n"
    "}\n"
    "function signed(n){return (n>0?'+':'−')+Math.abs(n)+'‰'}\n"
    "function mount(port) {\n"
    "  const now=port.now;\n"
    "  let state=null, stage='idle', picked=null, last=-Infinity, start=0, lastHold=0;\n"
    "  let request=0, selection=0, lastTicket=0, pending=0, confirmed=false, released=false;\n"
    "  const uint=n=>Number.isInteger(n)&&n>=0&&n<=4294967295;\n"
    "  const fresh=()=>state && now()-last>=0 && now()-last<150 && state.fresh &&\n"
    "    ((Math.abs(state.left)<=100 && Math.abs(state.right)<=100) ||\n"
    "     (selection && picked && picked.tracks===forward12Tag && state.left===120 && state.right===120)) &&\n"
    "    (selection && (state.phase==='RUNNING' || state.phase==='STOPPING')\n"
    "      ? outputMatches(state) : !state.left && !state.right && !state.lc && !state.rc);\n"
    "  function outputMatches(x){\n"
    "    if(picked.tracks)return (x.left===0 && x.right===0) ||\n"
    "      (x.left===picked.value && x.right===picked.other);\n"
    "    if(picked.ctl){\n"
    "      const dir=Math.sign(picked.goal);\n"
    "      return (x.left===0 && x.right===0) ||\n"
    "             (Math.sign(x.left)===dir && Math.sign(x.right)===dir);\n"
    "    }\n"
    "    if(picked.target===1 && (x.right || x.rc))return false;\n"
    "    if(picked.target===2 && (x.left || x.lc))return false;\n"
    "    if(!picked.target && x.left!==x.right)return false;\n"
    "    const v=picked.target===2?x.right:x.left;\n"
    "    return !v || Math.sign(v)===(picked.d==='F'?1:-1);\n"
    "  }\n"
    "  function show(title,hint){\n"
    "    $('phase').textContent=title;\n"
    "    $('hint').textContent=hint;\n"
    "  }\n"
    "// The operator tab validates progress independently from the UART parser.\n"
    "let lastUpdate=0,seen=0,lastKey=-Infinity,releaseCause='';\n"
    "let capL=0,capR=0;\n"
    "  let lateReply='',finalAt=null,releasePending=false;\n"
    "  $('again').onclick=()=>location.reload();\n"
    "function abortHint(x){\n"
    "  if(x.reason==='released' && releaseCause)return releaseCause+' · 출력 0 확인';\n"
    "  if(x.reason==='not_still')return '정지 대기 시간 초과';\n"
    "  if(x.reason==='output')return '출력 불일치';\n"
    "  if(x.reason==='model_guard')return '구동 허가 조건 불충족';\n"
    "  if(x.reason==='pair_mismatch')return '좌우 방향 응답 불일치';\n"
    "  if(x.reason==='rx_start')return '출발 직전에 처리 중인 수신 데이터가 있어 중단';\n"
    "  if(x.reason==='rx_attach')return '속도 제어로 전환할 때 처리 중인 수신 데이터가 있어 중단';\n"
    "  if(x.reason==='rx_update')return '출력을 바꾸기 직전에 처리 중인 수신 데이터가 있어 중단';\n"
    "  const side=['','왼쪽','오른쪽','양쪽'][x.sides];\n"
    "  const issue={idle_moved:'비구동 궤도 움직임',no_start:'출발 실패',stopped:'회전 멈춤',reverse:'역방향',motion_unknown:'회전 미확인'}[x.reason];\n"
    "  return side && issue ? side+' '+issue+' · 엔코더' : (x.reason||'해제')+' · 출력 0 확인';\n"
    "}\n"
    "function total(p){\n"
    "  const n=1+(p.hi-p.lo)/p.step;\n"
    "  return p.restart?2*n:n+1;\n"
    "}\n"
    "function deadline(){\n"
    "  const n=1+(picked.hi-picked.lo)/picked.step;\n"
    "  const stepMs=(picked.ctl || picked.tracks===forward12Tag)?5020:1020;\n"
    "  return 2000+stepMs*n+2000*(picked.restart?n:1);\n"
    "}\n"
    "let previousMiss=0n;\n"
    "function searchProgress(x){\n"
    "  if(typeof x.miss!=='string' || !/^[0-9a-f]{16}$/.test(x.miss))return false;\n"
    "  const completed=n=>picked.restart?Math.floor(n/2):Math.max(0,n-1);\n"
    "  const done=completed(x.index), before=completed(seen);\n"
    "  const mask=BigInt('0x'+x.miss), all=(1n<<BigInt(done))-1n;\n"
    "  if((mask & ~all)!==0n || (mask & previousMiss)!==previousMiss ||\n"
    "     (mask!==previousMiss && (done!==before+1 || (mask^previousMiss)!==(1n<<BigInt(before)))) ||\n"
    "     (!picked.restart && (mask & (mask+1n))!==0n) ||\n"
    "     (x.phase==='PASS' && mask===all))return false;\n"
    "  if(done===before)return true;\n"
    "  previousMiss=mask;\n"
    "  let first=0, missed=0, start=0;\n"
    "  const ranges=[];\n"
    "  for(let i=0;i<=done;i++){\n"
    "    if(i<done && (mask & (1n<<BigInt(i)))){\n"
    "      if(!start)start=40+i;\n"
    "      ++missed;\n"
    "    }else{\n"
    "      if(start)ranges.push(start===39+i?signed(start*-1):signed(-start)+'~'+signed(-39-i));\n"
    "      start=0;\n"
    "      if(!first && i<done)first=40+i;\n"
    "    }\n"
    "  }\n"
    "  $('value').textContent=first?signed(-first):'—';\n"
    "  $('seekCount').textContent='판정 '+done+' / 61 · 회전 '+(done-missed)+' · 미출발 '+missed;\n"
    "  $('missList').textContent=ranges.length?'미출발 '+ranges.join(', '):'미출발 없음';\n"
    "  return true;\n"
    "}\n"
    "function progress(x){\n"
    "  if(!uint(x.index) || !Number.isInteger(x.level))return false;\n"
    "  const count=total(picked);\n"
    "  if(x.index<seen || x.index>seen+1 || x.index>count)return false;\n"
    "  const rest=picked.restart;\n"
    "  const i=rest?Math.floor((x.index-1)/2):x.index-1;\n"
    "  const magnitude=picked.down?picked.hi-i*picked.step:picked.lo+i*picked.step;\n"
    "  const value=(!x.index || x.index===count || (rest && x.index%2===0))?0:\n"
    "              (picked.d==='F'?1:-1)*magnitude;\n"
    "  if(value!==x.level || (x.phase==='PASS' && x.index!==count))return false;\n"
    "  if(picked.seek && !searchProgress(x))return false;\n"
    "  if(x.index>seen){\n"
    "    seen=x.index;\n"
    "    $('next').textContent=picked.tracks?\n"
    "      (value?signed(value)+' / '+signed(picked.other):'0‰ / 0‰'):(value?signed(value):'0‰');\n"
    "    $('counter').textContent=seen+' / '+count;\n"
    "  }\n"
    "  return true;\n"
    "}\n"
    "\n"
    "  function controls(){\n"
    "    const p=plan();\n"
    "    $('plan').textContent=($('test').value==='pair' || $('test').value==='forward12')?\n"
    "      (p?p.key+' · 왼쪽 '+signed(p.value)+' / 오른쪽 '+signed(p.other)+\n"
    "         (p.tracks===forward12Tag?' · 5초':' · 1초'):'양쪽 방향을 선택해 줘.'):\n"
    "      p && p.room?'W · 출발 +90‰ · 5초 · ROOM-02 좌우 가변 PI · 143~172번':\n"
    "      p && p.floor?\n"
    "      'W · 출발 +90‰ · 5초 · 왼쪽 500 CPS 유지 · 오른쪽 500 → '+p.floor+' CPS (보정마다 최대 15씩 감소)':\n"
    "      $('test').value==='speed'?\n"
    "      (p?p.ctl+' · 양쪽 '+p.goal+' CPS · 출발 '+signed(p.value)+' · 5초':'보정 방식과 목표 속도를 선택해 줘.'):\n"
    "      !$('target').value?'구동할 궤도를 먼저 선택해 줘.':\n"
    "      p?['양쪽','왼쪽만','오른쪽만'][p.target]+' · 첫 요청 '+signed(p.value)+'　·　'+(Math.abs(p.value)/10).toFixed(1)+'%':\n"
    "      '1~100‰ 사이에서 양 끝을 간격에 맞춰 줘.';\n"
    "    $('form').disabled=stage!=='idle';\n"
    "    $('arm').disabled=!(stage==='idle' && p && fresh() && state.phase==='READY' && state.ticket>0);\n"
    "    $('stop').disabled=!['primed','running'].includes(stage);\n"
    "  }\n"
    "  // Keep only the last 20 events in this tab. Never record tickets or key events.\n"
    "  const events=[];\n"
    "  let lastPhase='',logView=null;\n"
    "  function record(text){\n"
    "    events.push(Math.floor(now())+' ms  '+text);\n"
    "    if(events.length>20)events.shift();\n"
    "    if(logView)logView.textContent=events.join('\\n');\n"
    "  }\n"
    "  function observe(x){\n"
    "    if(!x || !selection)return;\n"
    "    const link=' boot='+x.boot+' session='+x.session;\n"
    "    if(x.kind==='pv_ack'){\n"
    "      record('ACK q='+x.q+' accepted='+x.accepted+' pass='+x.finished_sel+' abort='+x.aborted_sel+link);\n"
    "    }else if(x.kind==='pv_state' && x.phase!==lastPhase){\n"
    "      lastPhase=x.phase;\n"
    "      record(x.phase+' sel='+x.sel+' target='+x.target+' index='+x.index+' level='+x.level+\n"
    "        ' fresh='+x.fresh+' PWM='+x.left+'/'+x.right+' CPS='+x.lc+'/'+x.rc+' '+x.reason+' owner='+x.owner+link);\n"
    "    }\n"
    "  }\n"
    "  function end(title,hint,verified=false){\n"
    "    stage='done'; show(title,hint); controls();\n"
    "    record(title+' · '+hint);\n"
    "    const box=document.createElement('details');\n"
    "    const label=document.createElement('summary');\n"
    "    label.textContent='마지막 통신 기록 보기';\n"
    "    logView=document.createElement('pre');\n"
    "    logView.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px';\n"
    "    logView.textContent=events.join('\\n');\n"
    "    box.style.cssText='margin-top:16px;padding:12px;background:white;border-radius:12px';\n"
    "    label.style.cssText='cursor:pointer;color:#006e62;font-weight:700';\n"
    "    box.append(label,logView);\n"
    "    document.querySelector('main').append(box);\n"
    "    $('again').hidden=!(verified && state && ['ABORTED','PASS'].includes(state.phase) &&\n"
    "                         state.fresh && !state.left && !state.right && !state.lc && !state.rc);\n"
    "    if(!$('again').hidden && picked && picked.room && state.updates){\n"
    "      const link=document.createElement('a');\n"
    "      link.href='/api/room02.csv';\n"
    "      link.download='room02-'+state.boot+'-'+state.session+'-'+state.sel+'.csv';\n"
    "      link.textContent='목표·속도·출력 CSV 저장 ('+state.updates+'회) · 다음 시험 전에 저장';\n"
    "      $('again').before(link);\n"
    "    }\n"
    "  }\n"
    "  function send(op,fields){\n"
    "    const q=++request;\n"
    "    if(op!=='RELEASE') pending=q;\n"
    "    try {\n"
    "      record('TX '+op+' q='+q+' sel='+selection);\n"
    "      port.send('BV,'+op+',b='+state.boot+',s='+state.session+',q='+q+fields);\n"
    "    } catch(e){lost()}\n"
    "  }\n"
    "  function release(cause){\n"
    "    if(stage==='primed'){stage='idle';show('준비 해제','새로 준비하면 다시 선택할 수 있어.');controls();return}\n"
    "    if(stage!=='running')return;\n"
    "    stage='stopping'; released=true; releasePending=true;\n"
    "    releaseCause=typeof cause==='string'?cause:'해제 요청';\n"
    "    show('해제 요청','정지 승인과 새 상태를 기다리고 있어.');controls();\n"
    "    send('RELEASE',',sel='+selection);\n"
    "  }\n"
    "  function lost(title='연결 종료'){\n"
    "    $('speed').textContent=$('pwm').textContent='— / —';\n"
    "    if(stage!=='done') end(title,(releaseCause?releaseCause+' · ':'')+'정지 미확인 · 자동 재개 없음');\n"
    "  }\n"
    "  function invalid(why='응답이 이번 회차와 일치하지 않아.'){\n"
    "    release();\n"
    "    if(stage!=='done')end('결과 미확인',why);\n"
    "  }\n"
    "  function receive(x){\n"
    "    try{observe(x)}catch{return invalid('응답 형식 오류')}\n"
    "    if(stage==='done') return;\n"
    "    if(!x || !uint(x.boot) || !uint(x.session) || !x.session) return invalid();\n"
    "    if(state && (x.boot!==state.boot || x.session!==state.session)) return lost();\n"
    "    if(x.kind==='pv_ack'){\n"
    "      const regular=pending!==0 && x.q===pending;\n"
    "      const stop=releasePending && x.q===request;\n"
    "      if(!state || !uint(x.q) || (!regular && !stop))return invalid('응답 번호 불일치');\n"
    "      if(lateReply==='ABORT'){\n"
    "        // A RELEASE sent behind a late HOLD is refused by the closed session.\n"
    "        // Consume only that matching refusal. Never extend the original deadline.\n"
    "        if(!stop || x.accepted!==false || x.finished_sel!==0 || x.aborted_sel!==0 ||\n"
    "           now()-finalAt>=150 || now()-last>=150)return invalid();\n"
    "        releasePending=false;\n"
    "        return;\n"
    "      }\n"
    "      if(x.aborted_sel!==undefined && x.aborted_sel!==0){\n"
    "        // A late refusal never confirms a stop. Await the owner's separate status.\n"
    "        if(x.accepted!==false || x.finished_sel!==0 || x.aborted_sel!==selection ||\n"
    "           !confirmed || !seen || finalAt!==null || !fresh() ||\n"
    "           !['RUNNING','STOPPING'].includes(state.phase) || state.sel!==selection ||\n"
    "           state.owner!==state.session || state.target!==picked.target)return invalid();\n"
    "        lateReply='ABORT'; finalAt=now(); stage='finishing'; controls();\n"
    "        show('중단 결과 확인 중','이번 회차의 정지 상태를 기다리고 있어.');\n"
    "      }else if(x.accepted===false && x.finished_sel===selection && confirmed &&\n"
    "         seen===total(picked) && state.level===0 && state.sel===selection &&\n"
    "         state.owner===state.session){\n"
    "        // A refusal after completion is not an ACK. Require a separate fresh PASS.\n"
    "        lateReply=stop?'RELEASE':'HOLD';\n"
    "        stage='finishing'; controls();\n"
    "        if(finalAt===null)finalAt=now();\n"
    "      }else if(x.accepted!==true || (x.finished_sel!==undefined && x.finished_sel!==0)){\n"
    "        return invalid('요청 거절 또는 응답 형식 오류');\n"
    "      }\n"
    "      if(regular){pending=0;if(x.q===selection)confirmed=true}\n"
    "      if(stop)releasePending=false;\n"
    "      return;\n"
    "    }\n"
    "    if(x.kind!=='pv_state' || !uint(x.ticket) || !uint(x.sel) || !uint(x.owner) ||\n"
    "       !Number.isInteger(x.proposed) || typeof x.fresh!=='boolean' ||\n"
    "       !Number.isInteger(x.lc) || !Number.isInteger(x.rc) || !Number.isInteger(x.left) || !Number.isInteger(x.right))return invalid();\n"
    "    // A suspended tab can resume with stale events already in its queue.\n"
    "    // Check the previous deadline before a new packet can refresh it.\n"
    "    if(state && (lateReply==='ABORT' || x.phase==='ABORTED') && now()-last>=150)\n"
    "      return invalid('중단 상태 수신 지연');\n"
    "    if(state && now()-last>=150){\n"
    "      tick();\n"
    "      if(stage==='done')return;\n"
    "    }\n"
    "    // A pre-SELECT READY may be in flight. It grants no lease and cannot refresh last.\n"
    "    if(stage==='running' && !confirmed && selection && pending===selection &&\n"
    "       state.phase==='READY' && x.phase==='READY' && x.fresh && x.ticket>lastTicket &&\n"
    "       x.owner===0 && x.sel===0 && x.index===0 && x.level===0 && x.proposed===0 &&\n"
    "       x.reason==='' && x.sides===0 && !x.left && !x.right && !x.lc && !x.rc)return;\n"
    "    state=x; last=now();\n"
    "    $('speed').textContent=x.fresh?x.lc+' / '+x.rc:'— / —';\n"
    "    $('pwm').textContent=x.fresh?x.left+'‰ / '+x.right+'‰':'— / —';\n"
    "    if(!selection){\n"
    "      if(!['WAIT','READY'].includes(x.phase)) return end('회차 잠김','이미 시작된 회차야. 이 창에서는 이어서 실행하지 않아.');\n"
    "      if(x.phase!=='READY' || !fresh() || !x.ticket){\n"
    "        if(stage==='primed')release();\n"
    "        show('상태 대기','새 정지 표본을 기다리고 있어.');\n"
    "      }else if(stage==='idle')show('준비 가능','조건을 고르고 시험 준비를 눌러 줘.');\n"
    "      controls();return;\n"
    "    }\n"
    "    if(x.owner!==state.session || x.sel!==selection) return invalid();\n"
    "    if(x.tracks!==picked.tracks)return invalid('좌우 방향 응답 불일치');\n"
    "    if(x.target!==picked.target)return invalid('구동할 궤도가 선택과 달라.');\n"
    "    if(x.phase==='UNCONFIRMED'){\n"
    "      const why=['stopped','no_start','reverse','motion_unknown','idle_moved',\n"
    "                 'model_guard','rx_start','rx_attach','rx_update'].includes(x.reason)\n"
    "        ? abortHint(x)+' · ' : '';\n"
    "      return end('정지 미확인',why+'정지 근거 부족 · 재시도 금지');\n"
    "    }\n"
    "    if(picked.ctl){\n"
    "      if(x.ctl!==picked.ctl || x.goal!==picked.goal || !uint(x.updates) ||\n"
    "         x.updates<lastUpdate || x.updates>47 ||\n"
    "         (!x.index && x.updates) || (x.phase==='PASS' && !x.updates))\n"
    "        return invalid('보정 방식, 목표 속도 또는 보고 순번이 달라.');\n"
     "      const split=picked.floor;\n"
    "      if(split && (x.goalR!==Math.max(split,500-15*x.updates) || (x.phase==='PASS' && x.goalR!==split)))\n"
    "        return invalid('오른쪽 목표와 보정 순번이 맞지 않아.');\n"
    "      if(!split && 'goalR' in x)return invalid('다른 시험의 목표가 수신됐어.');\n"
    "      if(picked.room){\n"
    "        if(!Array.isArray(x.path) || x.path.length!==5 || !x.path.every(uint))\n"
    "          return invalid('경로 기록 누락');\n"
    "        const [ms,id,l,r,hit]=x.path;\n"
    "        if(ms>=5000 || hit>1 || (!x.updates && (ms || id || hit || l!==500 || r!==500)) ||\n"
    "           (x.updates && ms<300) || (ms<2597 ? id!==0 : id<143 || id>172) ||\n"
    "           l<230 || l>500 || r<230 || r>500 || (id===169 && (r!==230 || !hit)) ||\n"
    "           (x.phase==='PASS' && ms<4880))return invalid('경로 시각 또는 목표 불일치');\n"
    "      }else if('path' in x)return invalid('경로 시험 기록이 섞였어.');\n"
    "      let counts='';\n"
    "      if(picked.goal===500){\n"
    "        const valid=(v,old)=>uint(v) && v>=old && v-old<=x.updates-lastUpdate;\n"
    "        if(!valid(x.capL,capL) || !valid(x.capR,capR))return invalid('10% 출력 횟수가 보고와 맞지 않아.');\n"
    "        capL=x.capL; capR=x.capR;\n"
    "        counts=' · 10% 출력 좌 '+capL+'회 / 우 '+capR+'회';\n"
    "      }\n"
    "      lastUpdate=x.updates;\n"
    "      const goals=picked.room?'PI · '+(x.path[1]?x.path[1]+'번':'준비 구간')+\n"
    "        ' · 목표 좌 '+x.path[2]+' / 우 '+x.path[3]:\n"
    "        split?'PI · 목표 좌 '+x.goal+' / 우 '+x.goalR:picked.ctl+'  /  '+picked.goal;\n"
    "      if(picked.room)counts+=x.path[4]?' · 230 선택':' · 230 미선택';\n"
    "      $('compare').textContent=goals+' CPS  /  보고 '+x.updates+'회'+counts;\n"
    "    }else if('ctl' in x || 'goal' in x || 'goalR' in x || 'updates' in x || 'path' in x)\n"
    "      return invalid('듀티 시험에 속도 시험 기록이 섞였어.');\n"
    "    if(finalAt!==null && (now()-finalAt>=150 || x.phase!==(lateReply==='ABORT'?'ABORTED':'PASS')))\n"
    "      return invalid('완료 응답 지연 또는 상태 변경');\n"
    "    if(x.phase==='CANCELLED')return end('시작 취소','시험 명령이 나가기 전에 취소됐어.');\n"
    "    if(x.phase==='ABORTED' && (!fresh() || x.ticket!==0 || x.proposed!==0 ||\n"
    "       !uint(x.sides) || x.sides>3 || typeof x.reason!=='string' || !x.reason || !progress(x)))\n"
    "      return invalid('중단 시점의 진행 또는 정지 상태 미확인');\n"
    "    if(x.phase==='PASS' && !fresh())return invalid('완료 시점의 출력 또는 정지 상태 미확인');\n"
    "    if(!fresh()){release('상태 또는 출력 확인 실패');return}\n"
    "    if(x.phase==='ABORTED'){\n"
    "      if(picked.seek && x.reason==='no_start' && x.index===total(picked) &&\n"
    "         x.miss==='1fffffffffffffff')\n"
    "        return end('전 구간 미출발 · 정지 확인','61개 단계를 모두 기록했어. 회전이 확인된 단계는 없어.',true);\n"
    "      return end('중단 · 정지 확인',abortHint(x),true);\n"
    "    }\n"
    "    if(!progress(x))return invalid();\n"
    "    if(x.phase==='PASS'){\n"
    "      if(!confirmed || x.proposed!==picked.value || x.reason!=='' || x.sides!==0 ||\n"
    "         x.ticket!==0 || (released && !releasePending && lateReply!=='RELEASE'))return invalid('완료 조건 불일치');\n"
    "      if(pending || releasePending){\n"
    "        // PASS arrived first. No more HOLDs. A missing response cannot yield success.\n"
    "        if(finalAt===null)finalAt=now();\n"
    "        stage='finishing'; controls();\n"
    "        return show('마지막 응답 확인 중','출력 0 · 이번 회차의 응답을 대조하고 있어.');\n"
    "      }\n"
    "      if(!picked.seek)$('value').textContent=signed(x.proposed)+(picked.tracks?' / '+signed(picked.other):'');\n"
    "      if(lateReply)return end('보드 완료 · 정지 확인',\n"
    "          (lateReply==='RELEASE'?'해제':'마지막 유지')+' 요청은 시험 종료 후 도착했어. 재실행하지 마.',true);\n"
    "      return end('시험 완료 · 정지 확인','이제 키를 놓아도 돼. 이번 회차는 끝났어.',true);\n"
    "    }\n"
    "    if(!['RUNNING','STOPPING'].includes(x.phase) || x.proposed!==0)return invalid();\n"
    "    if(stage==='running'){\n"
    "      if(x.phase==='STOPPING')show('정지 확인 중','결과가 나올 때까지 '+picked.key+' 키를 유지해 줘.');\n"
    "      if(now()-start>=deadline())return release('시험 시간 초과');\n"
    "      if(now()-lastKey>=1200)return release('키 반복 끊김');\n"
    "      if(!document.hasFocus() || document.hidden)return release('창 전환');\n"
    "      if(confirmed && !pending && x.ticket>lastTicket && now()-lastHold>=80){\n"
    "        lastTicket=x.ticket;lastHold=now();\n"
    "        send('HOLD',',k='+x.ticket+',sel='+selection+(picked.tracks?',tracks='+picked.tracks:''));\n"
    "      }\n"
    "    }\n"
    "  }\n"
    "  function tick(){\n"
    "    if(stage==='done')return;\n"
    "    if(finalAt!==null && now()-finalAt>=150)return invalid('마지막 응답 확인 시간 초과');\n"
    "    if(now()-last>=150){\n"
    "      if(selection && stage==='running')release('상태 수신 지연');\n"
    "      if(selection && now()-last>=350)return lost('상태 수신 지연 '+Math.floor(now()-last)+' ms');\n"
    "      if(stage==='primed')release();\n"
    "      $('speed').textContent=$('pwm').textContent='— / —';\n"
    "      controls();\n"
    "    }\n"
    "    if(stage==='running' && now()-start>=deadline())release('시험 시간 초과');\n"
    "    if(stage==='running' && now()-lastKey>=1200)release('키 반복 끊김');\n"
    "    if(selection && now()-start>=deadline()+(released?650:450))lost('시험 시간 초과');\n"
    "  }\n"
    "  $('arm').onclick=()=>{\n"
    "    if(stage!=='idle' || !fresh() || !plan() || state.phase!=='READY' || !state.ticket)return;\n"
    "    picked=plan(); stage='primed'; controls(); $('arm').blur();\n"
    "    show('키 입력 대기',picked.key+' 키만 누르고 있어 줘. 놓으면 즉시 해제를 요청해.');\n"
    "  };\n"
    "  let saved=null;\n"
    "  function configure(){\n"
    "    if(stage!=='idle')return;\n"
    "    const speed=$('test').value==='speed';\n"
    "    const split=!!splitPlan();\n"
    "    $('speedFields').hidden=!speed;\n"
    "    $('comparison').hidden=!(speed || split);\n"
    "    $('ctl').disabled=$('goal').disabled=!speed;\n"
    "    const allow500=speed && $('ctl').value==='PI' && $('dir').value==='F';\n"
    "    $('goal').querySelector('[value=\"500\"]').disabled=!allow500;\n"
    "    if(!allow500 && $('goal').value==='500')$('goal').value='';\n"
    "    const pair=$('test').value==='pair';\n"
    "    const fixed=pair || $('test').value==='forward12';\n"
    "    $('pairFields').hidden=$('tracks').disabled=!pair;\n"
    "    if(!pair)$('tracks').value='';\n"
    "    $('dir').parentElement.hidden=fixed || split;\n"
    "    $('target').parentElement.hidden=$('mode').parentElement.hidden=speed || split || fixed;\n"
    "    $('lo').closest('.row').hidden=speed || split || fixed;\n"
    "    if(fixed){\n"
    "      $('seekNote').hidden=$('seekLog').hidden=true;\n"
    "      $('stepTitle').textContent='왼쪽 / 오른쪽 요청';\n"
    "      $('valueTitle').textContent='완료한 좌우 듀티';\n"
    "      controls();\n"
    "      return;\n"
    "    }\n"
    "    if(speed || split){\n"
    "      $('dir').disabled=split;\n"
    "      $('seekNote').hidden=$('seekLog').hidden=true;\n"
    "      $('valueTitle').textContent='완료한 출발 듀티';\n"
    "      $('stepTitle').textContent='출발 단계 요청';\n"
    "      $('compare').textContent='보고 대기';\n"
    "      controls();\n"
    "      return;\n"
    "    }\n"
    "    $('dir').disabled=false;\n"
    "    $('stepTitle').textContent='요청 듀티';\n"
    "    $('goal').value=$('ctl').value='';\n"
    "    const seek=['SEEK','SSTEP'].includes($('mode').value);\n"
    "    const ids=['dir','lo','hi','step'];\n"
    "    if(seek && !saved)saved=ids.map(id=>$(id).value);\n"
    "    if(saved){\n"
    "      const values=seek?['R',40,100,1]:saved;\n"
    "      ids.forEach((id,i)=>{$(id).value=values[i];$(id).disabled=seek});\n"
    "      if(!seek)saved=null;\n"
    "    }\n"
    "    if(seek && $('target').value==='0')$('target').value='';\n"
    "    $('target').querySelector('[value=\"0\"]').disabled=seek;\n"
    "    $('seekNote').hidden=$('seekLog').hidden=!seek;\n"
    "    $('valueTitle').textContent=seek?'처음 회전을 확인한 단계':'완료한 첫 단계';\n"
    "    $('seekCount').textContent='판정 0 / 61';\n"
    "    controls();\n"
    "  }\n"
    "  $('form').oninput=configure;\n"
    "  $('stop').onclick=release;\n"
    "  addEventListener('keydown',e=>{\n"
    "    if(stage!=='primed' && stage!=='running')return;\n"
    "    e.preventDefault();\n"
    "    if(e.code!=='Key'+picked.key || e.ctrlKey || e.altKey || e.metaKey || e.shiftKey || e.isComposing)return release('다른 키 입력');\n"
    "    if(stage==='running'){\n"
    "      if(now()-lastKey>=1200 || !e.repeat)return release('키 반복 끊김');\n"
    "      lastKey=now();return;\n"
    "    }\n"
    "    if(e.repeat || stage!=='primed')return;\n"
    "    lastKey=now();\n"
    "    if(!fresh() || document.hidden || !document.hasFocus() || state.phase!=='READY')return release();\n"
    "    stage='running'; start=lastHold=now(); lastTicket=state.ticket;\n"
    "    selection=request+1;\n"
    "    show('구동 시험 중',picked.key+' 키를 유지해 줘.');controls();\n"
    "    const p=picked;\n"
    "    if(p.tracks){\n"
    "      send('PAIR1',',k='+state.ticket+',tracks='+p.tracks);\n"
    "      return;\n"
    "    }\n"
    "    if(p.ctl){\n"
    "      send('SPEED5',',k='+state.ticket+',d='+p.d+',cps='+Math.abs(p.goal)+',start='+p.lo+',ctl='+p.ctl);\n"
    "      return;\n"
    "    }\n"
    "    send(['SELECT','LEFT','RIGHT'][p.target],',k='+state.ticket+',m='+p.m+',d='+p.d+',lo='+p.lo+',hi='+p.hi+',step='+p.step);\n"
    "  });\n"
    "  addEventListener('keyup',e=>{if(stage==='running' && e.code==='Key'+picked.key)release(picked.key+' 키 해제')});\n"
    "  for(const name of ['blur','pagehide'])addEventListener(name,()=>release('창 전환'));\n"
    "  document.addEventListener('visibilitychange',()=>{if(document.hidden)release('창 전환')});\n"
    "  document.addEventListener('freeze',()=>release('화면 일시 중단'));\n"
    "  configure();\n"
    "  port.bind(receive,tick,lost);\n"
    "}\n"
    "</script>\n"
    "<script>\n"
    "// The ESP serves this page on its own origin. No automatic reconnection.\n"
    "function connectPreview(){\n"
    "  const ws=new WebSocket((location.protocol==='https:'?'wss:':'ws:')+'//'+location.host+'/ws');\n"
    "  let timer=null,lastState=performance.now();\n"
    "  mount({\n"
    "    now:()=>performance.now(),\n"
    "    send(text){\n"
    "      if(ws.readyState!==WebSocket.OPEN || ws.bufferedAmount>0){\n"
    "        ws.close();\n"
    "        throw Error('연결 지연');\n"
    "      }\n"
    "      ws.send(text);\n"
    "    },\n"
    "    bind(receive,tick,lost){\n"
    "      let ended=false;\n"
    "      function disconnect(){\n"
    "        if(ended)return;\n"
    "        ended=true;\n"
    "        clearInterval(timer);\n"
    "        lost();\n"
    "        ws.close();\n"
    "      }\n"
    "      ws.onopen=()=>{if(!ended)ws.send('HELLO')};\n"
    "      ws.onmessage=e=>{\n"
    "        if(ended)return;\n"
    "        let x;\n"
    "        try{x=JSON.parse(e.data)}catch{disconnect();return}\n"
    "        if(!x || typeof x!=='object'){disconnect();return}\n"
    "        // Legacy telemetry is still published for observers.\n"
    "        if(x.kind==='pv_state')lastState=performance.now();\n"
    "        else if(x.kind!=='pv_ack')return;\n"
    "        receive(x);\n"
    "      };\n"
    "      ws.onclose=ws.onerror=disconnect;\n"
    "      window.addEventListener('offline',disconnect);\n"
    "      window.addEventListener('pagehide',disconnect);\n"
    "      timer=setInterval(()=>{\n"
    "        tick();\n"
    "        if(performance.now()-lastState>=2000)disconnect();\n"
    "      },25);\n"
    "    }\n"
    "  });\n"
    "}\n"
    "connectPreview();\n"
    "</script>\n"
    "</html>\n";
#else
static const char PAGE[] =
    "<!doctype html><html lang='ko'><head><meta charset='utf-8'>\n"
    "<meta name='viewport' content='width=device-width,initial-scale=1'>\n"
    "<title>궤도 로봇 · 무선 제어</title>\n"
    "<style>\n"
    "*{box-sizing:border-box}body{margin:0;padding:20px;background:#eef2f6;color:#15263a;font-family:system-ui,-apple-system,'Segoe UI',sans-serif;font-size:14px;line-height:1.5}\n"
    ".shell{max-width:1280px;margin:auto}h1,h2,p{margin:0}h1{font-size:24px;letter-spacing:-.6px}h2{font-size:17px}p{overflow-wrap:anywhere}button{font:inherit;font-weight:700;cursor:pointer;border:1px solid #becbd8;border-radius:9px;background:#fff;color:#20364d;padding:10px 14px;min-height:44px}button:disabled{color:#738393;background:#eef1f5;border-color:#dbe2e9;cursor:not-allowed}button:focus-visible,summary:focus-visible,textarea:focus-visible{outline:3px solid #1864ab;outline-offset:3px}\n"
    ".top-bar{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:16px}.eyebrow{font-size:11px;letter-spacing:1.8px;font-weight:800;color:#476888}.sub-note{color:#536779;font-size:12px}.top-bar .sub-note{max-width:520px}\n"
    ".status-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin-bottom:16px}.status-item{font-size:12px;font-weight:650;background:#fff;border:1px solid #d7e0e8;border-top:3px solid #9aabbc;border-radius:8px;padding:10px;min-height:64px}.status-item.good{border-top-color:#25836b}.status-item.warn{border-top-color:#bc7817}.status-item.bad{border-top-color:#cb3f49}\n"
    ".main-grid{display:grid;grid-template-columns:minmax(340px,.9fr) minmax(0,1.35fr);gap:16px;align-items:start}.main-grid>*{min-width:0}.card,fieldset{min-width:0;background:#fff;border:1px solid #d7e0e8;border-radius:12px;padding:18px;margin:0}.card-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px}.card-head .sub-note{text-align:right}.btn-row{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}.arm-row{display:grid;grid-template-columns:1fr 1.15fr;gap:10px;margin:12px 0}#arm:not(:disabled){background:#e8f1fc;border-color:#82a9d3;color:#134e88}#disarm{min-height:52px;font-size:17px}#disarm:not(:disabled){background:#b82d3b;border-color:#b82d3b;color:#fff}#ping{font-size:12px;padding:6px 10px}\n"
    ".direction-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));grid-template-areas:'. forward .' 'left hold right' '. reverse .';gap:8px;margin:16px auto;max-width:370px}.direction-grid button{min-height:54px;touch-action:none;user-select:none;font-size:16px}.direction-grid button:not(:disabled):active{background:#dceafa;border-color:#2166a8}#forward{grid-area:forward}#reverse{grid-area:reverse}#left{grid-area:left}#right{grid-area:right}.hold-label{grid-area:hold;align-self:center;text-align:center;font-size:12px;color:#536779}.log-box{margin-top:8px;padding:8px 10px;background:#f3f6fa;border-radius:6px;min-height:34px;font-size:12px}#motion_hint{font-weight:700;color:#234e7a}.command-log{margin-top:12px}.command-log summary{font-size:12px;color:#536779}\n"
    ".summary{padding:14px;border-radius:8px;background:#f0f4f8;border-left:4px solid #7f95ac;margin-bottom:14px;min-height:87px}.summary.good{background:#eef8f3;border-color:#25836b}.summary.warn{background:#fff7e9;border-color:#bc7817}.summary.bad{background:#fff0f1;border-color:#cb3f49}#robot_summary{font-size:20px;font-weight:800;line-height:1.35;margin-bottom:5px}.badge{font-size:12px;font-weight:700;border-radius:5px;padding:3px 8px;background:#eef2f6;white-space:nowrap}.badge.good{color:#14634c;background:#e7f5ed}.badge.warn{color:#86520a;background:#fff0d3}.badge.bad{color:#a42131;background:#ffe5e8}\n"
    ".metrics{width:100%;border-collapse:collapse;table-layout:fixed}.metrics th{font-size:12px;color:#536779;font-weight:600;padding:8px 4px;border-bottom:1px solid #e1e7ee}.metrics td{padding:10px 4px;text-align:center;border-bottom:1px solid #e1e7ee;font-size:25px;font-weight:750;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.metrics th:first-child{width:29%;text-align:left}.metrics .count{font-size:14px;font-weight:600}.request-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:14px}.request-grid>div{padding:10px;background:#f3f6fa;border-radius:6px}.request-grid strong{font-size:19px;font-variant-numeric:tabular-nums}.foot-note{margin-top:10px}.telemetry-meta{display:flex;flex-wrap:wrap;gap:4px 16px;margin-top:10px;font-size:12px;color:#536779}summary{cursor:pointer;font-weight:650;min-height:34px;padding:6px 0}pre,textarea{font:12px/1.45 ui-monospace,monospace;background:#172536;color:#d7e6f5;border-radius:7px;padding:12px;overflow:auto;margin:6px 0 0}#data{max-height:340px}#distance_data{width:100%;max-height:180px;resize:vertical}.raw-panel{margin-top:14px;border-top:1px solid #e1e7ee;padding-top:6px}.advanced{margin-top:16px}legend{font-size:14px;font-weight:700;padding:0 6px}.advanced fieldset{padding:12px 18px}.advanced .sub-note{max-width:900px}\n"
    "@media(max-width:900px){body{padding:12px}.status-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.main-grid{grid-template-columns:minmax(0,1fr)}.card{padding:14px}.top-bar{gap:6px}h1{font-size:22px}.status-item{min-height:58px}.metrics td{font-size:23px}}\n"
    "@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto}}\n"
    ".slow-box{margin:12px 0;padding:12px;background:#f3f7fc;border:1px solid #ccdaea;border-radius:10px}\n"
    ".slow-top{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;font-weight:700}\n"
    ".slow-box select{font:inherit;min-height:38px;padding:6px 9px;background:white;color:#183451;border:1px solid #92adc9;border-radius:6px;max-width:100%}\n"
    ".slow-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:10px 0;font-weight:650;font-size:13px}.slow-grid select{display:block;width:100%;margin-top:4px;font-size:14px}\n"
    "#slow_plan{white-space:pre-line;font-weight:700;color:#80400c;background:#fff1d7;border-radius:6px;padding:8px;margin-bottom:7px}#slow_done button{margin:8px 4px 0 0;font-size:13px}#slow_data{width:100%}\n"
    "#manual_grid[hidden]{display:none}\n"
    "</style></head><body><main class='shell'>\n"
    "<header class='top-bar'><div><p class='eyebrow'>TRACKED MOBILE ROBOT</p><h1>무선 수동 제어</h1></div>\n"
    WIFI_UART_PARTIAL_TEST_BANNER
    "<p class='sub-note'>브라우저 ↔ ESP32 ↔ STM32<br>창 전환·포커스 이탈 시 제어를 해제합니다.</p></header>\n"
    "<div class='status-grid'>\n"
    "<p id='link' class='status-item'>연결 확인 중</p><p id='stm' class='status-item'>STM TEL 수신 대기</p>\n"
    "<p id='startup' class='status-item'>부팅 응답 새 상태 확인 대기</p><p id='control' class='status-item'>제어 상태 수신 대기</p></div>\n"
    "<div class='main-grid'>\n"
    "<section class='card' aria-label='주행 제어'><div class='card-head'><h2>주행 제어</h2><button id='ping' type='button' disabled>PING · 연결 확인</button></div>\n"
    "<div class='slow-box'>\n"
    "<div class='slow-top'><label for='slow_mode'>조종 방식</label><select id='slow_mode' autocomplete='off' disabled>\n"
    "<option value='manual'>일반 조종</option><option value='start'>저속 · 정지 출발</option><option value='reduce'>저속 · 출력 하향</option></select></div>\n"
    "<div id='slow_panel' hidden>\n"
    "<div class='slow-grid'>\n"
    "<label>방향<select id='slow_dir' autocomplete='off' disabled><option value=''>선택</option><option value='1'>W · 전진</option><option value='-1'>S · 후진</option></select></label>\n"
    "<label>요청 크기 (mm/s)<select id='slow_level' autocomplete='off' disabled><option value=''>선택</option>\n"
    "<option>34</option><option>40</option><option>50</option><option>60</option><option>67</option><option>80</option></select></label>\n"
    "</div>\n"
    "<p id='slow_plan'></p><p class='sub-note'>W 또는 S 한 키만 사용합니다. 키를 놓으면 0 요청 후 제어를 해제합니다. 목표 출력은 최대 2초입니다.</p>\n"
    "</div>\n"
    "<div id='slow_done' hidden>\n"
    "<button id='slow_report' type='button' disabled>이번 기록 보기</button>\n"
    "<button id='slow_reset' type='button' disabled>시험 종료 · 일반으로</button>\n"
    "<textarea id='slow_data' aria-label='저속 시험 기록 JSON' rows='5' readonly hidden></textarea>\n"
    "</div>\n"
    "</div>\n"
    "<p id='manual_help' class='sub-note'>ARM 후 WASD로 조종하세요. 두 키를 오래 누르면 제어가 풀릴 수 있습니다.<br>긴 곡선은 한 키만 사용하세요. Q=W+A · E=W+D · Z=S+A · C=S+D<br>곡선 키와 다른 방향 키가 겹치면 속도 0을 요청합니다.</p>\n"
    "<div class='arm-row'><button id='arm' type='button' disabled>ARM · 속도 0</button><button id='disarm' type='button' disabled>DISARM · 제어 해제</button></div>\n"
    "<div id='manual_grid' class='direction-grid'>\n"
    "<button id='forward' type='button' disabled>W ↑ 전진</button><button id='reverse' type='button' disabled>S ↓ 후진</button>\n"
    "<button id='left' type='button' disabled>A ↶ 좌회전</button><button id='right' type='button' disabled>D ↷ 우회전</button>\n"
    "<p class='hold-label'>누르는 동안<br>방향 입력</p></div>\n"
    "<p id='motion_hint' class='log-box'>방향 입력 대기</p>\n"
    "<p id='manual_limits' class='sub-note foot-note'>마지막 키나 버튼 해제 → 속도 0 요청 · Space / Esc → DISARM<br>요청값 · 전후진 ±100 mm/s · 제자리 ±500 mrad/s · 이동 중 회전 ±250 mrad/s</p>\n"
    "<p class='sub-note foot-note'>멈추지 않거나 예상 밖으로 움직이면 물리 S0를 사용하세요.</p>\n"
    "<details class='command-log' open><summary>명령 처리 상태</summary><p id='command_notice' class='log-box'>명령 송신 대기</p><p id='command_result' class='log-box'>명령 결과 수신 대기</p></details>\n"
    "</section>\n"
    "<section class='card' aria-label='실시간 피드백'><div class='card-head'><h2>실시간 피드백</h2><span id='feedback_state' class='badge'>수신 대기</span></div>\n"
    "<div id='feedback_summary' class='summary'><p id='robot_summary' role='status'>상태 확인 중</p><p id='robot_reason' class='sub-note'>새 STM 데이터를 기다립니다.</p></div>\n"
    "<table class='metrics' aria-label='좌우 구동 피드백'><thead><tr><th scope='col'>STM 관측값</th><th scope='col'>왼쪽 궤도</th><th scope='col'>오른쪽 궤도</th></tr></thead><tbody>\n"
    "<tr><th scope='row'>PWM (%)</th><td id='left_pwm_value'>—</td><td id='right_pwm_value'>—</td></tr>\n"
    "<tr><th scope='row'>엔코더 (count/s)</th><td id='left_cps_value'>—</td><td id='right_cps_value'>—</td></tr>\n"
    "<tr><th scope='row'>누적 count</th><td id='left_count_value' class='count'>—</td><td id='right_count_value' class='count'>—</td></tr></tbody></table>\n"
    "<div class='request-grid'><div><p class='sub-note'>STM에 반영된 전후진 요청</p><strong id='vx_value'>—</strong> <span class='sub-note'>mm/s</span></div><div><p class='sub-note'>STM에 반영된 회전 요청</p><strong id='w_value'>—</strong> <span class='sub-note'>mrad/s</span></div></div>\n"
    "<p class='sub-note foot-note'>요청값은 실측 차체 속도가 아닙니다. PWM/CPS 0과 실제 정지는 함께 확인하세요.</p>\n"
    "<div class='telemetry-meta'><span id='tel_age_value'>TEL 나이 —</span><span id='encoder_state'>엔코더 미확인</span><span>배터리 전압 미계측 · 셀 알람 사용</span></div>\n"
    "<details class='raw-panel' id='raw_panel'><summary>진단 · 원본 JSON</summary><p class='sub-note'>READY는 이번 부팅의 응답 확인입니다. 연결이 끊기면 아래 JSON은 마지막 수신값입니다.</p><pre id='data'></pre></details>\n"
    "</section></div>\n"
    "<section class='advanced' aria-label='공중 거리 시험'><fieldset><legend>공중 궤도 거리 시험 · 선택 기능</legend>\n"
    "<p class='sub-note'>양쪽 궤도를 띄운 상태에서 사용하세요. 거리는 ARM 전에 선택하며, 실행 후 다음 시험은 새 ARM이 필요합니다. 거리 버튼을 놓으면 DISARM으로 중단합니다.</p>\n"
    "<div class='btn-row'><button id='distance_50' type='button' disabled>5 cm</button><button id='distance_100' type='button' disabled>10 cm</button><button id='distance_150' type='button' disabled>15 cm</button><button id='distance_200' type='button' disabled>20 cm</button></div>\n"
    "<div class='btn-row'><button id='distance_move' type='button' style='touch-action:none;user-select:none;min-height:48px' disabled>선택 거리 전진 · 누르는 동안</button><button id='distance_report' type='button' disabled>거리 기록 복사</button></div>\n"
    "<p id='distance_hint' class='log-box'>거리 시험 준비 대기</p><p id='distance_copy_status' class='sub-note' role='status' aria-live='polite'></p><textarea id='distance_data' aria-label='거리 기록 JSON' readonly hidden rows='6'></textarea>\n"
    "</fieldset></section></main>\n"
    "<script>\n"
    "\n"
    "const byId=id=>document.getElementById(id);\n"
    "const link=byId('link'), stm=byId('stm'), startup=byId('startup'), data=byId('data');\n"
    "const notice=byId('command_notice'), result=byId('command_result'), control=byId('control');\n"
    "const ping=byId('ping'), disarm=byId('disarm'), arm=byId('arm');\n"
    "let socket=null, retry=null, watchdog=null, buttonTimer=null, commandTimer=null, controlTimer=null;\n"
    "let boot=null, session=null, startupFinished=false, nextId=1, ignoredThrough=0, pending=null, nextPingAt=0;\n"
    "let offer=null, offerAt=0, ticketDeadline=0, usedTicket=0, intent=false, controlId=0, nextCmdAt=0;\n"
    "let armWait=null;\n"
    "let motion=null, releaseZero=false, latestTel=null, latestTelAt=0;\n"
    "const motionButtons=['forward','reverse','left','right'].map(byId);\n"
    "const pointerButtons=motionButtons.concat(byId('distance_move'));\n"
    "const motionHint=byId('motion_hint');\n"
    "// Fixed open-loop requests, not calibrated vehicle speeds.\n"
    "const motionValues={forward:[100,0],reverse:[-100,0],left:[0,500],right:[0,-500],distance_move:[100,0]};\n"
    "// Inserted into the embedded PAGE; no direct hardware or network access here.\n"
    "const distanceButtons=[50,100,150,200].map(mm=>byId('distance_'+mm));\n"
    "const distanceButton=byId('distance_move'),distanceHint=byId('distance_hint');\n"
    "let distanceGoal=50,distanceArmSeq=null,distanceStill=null,distanceTrial=null,distanceRunsDropped=0;\n"
    "const distanceRuns=[];\n"
    "function distanceZero(r){\n"
    " return r.vx_mmps===0&&r.w_mradps===0&&r.left_pwm===0&&r.right_pwm===0&&r.left_cps===0&&r.right_cps===0;\n"
    "}\n"
    "function distanceSample(r){\n"
    " return r!==null&&r.source==='STM_UART'&&r.startup_state==='READY'&&r.stm_connected&&!r.stm_stale&&\n"
    "  r.stm_age_ms<250&&r.encoder_valid&&r.encoder_arm_valid&&distanceArmSeq!==null&&r.encoder_arm_seq===distanceArmSeq;\n"
    "}\n"
    "function distancePoint(r){\n"
    " return {ms:performance.now(),tel_count:r.tel_count,stm_t_ms:r.stm_t_ms,encoder_t_ms:r.encoder_t_ms,\n"
    "  encoder_arm_seq:r.encoder_arm_seq,last_seq:r.last_seq,state:r.state,reason:r.reason,\n"
    "  command:[r.vx_mmps,r.w_mradps],pwm:[r.left_pwm,r.right_pwm],cps:[r.left_cps,r.right_cps],\n"
    "  left_count:r.left_count,right_count:r.right_count,stm_age_ms:r.stm_age_ms,drop:r.drop,err:r.err};\n"
    "}\n"
    "function distanceInterrupt(reason){\n"
    " if(distanceTrial!==null&&distanceTrial.phase==='RUNNING'){\n"
    "  distanceTrial.phase='ABORTED';distanceTrial.stop_reason=reason;distanceTrial.stop_ms=performance.now();\n"
    " }\n"
    "}\n"
    "function distanceReset(){\n"
    " distanceInterrupt('CONTROL_RESET');distanceArmSeq=null;distanceStill=null;distanceTrial=null;\n"
    "}\n"
    "function distanceReady(){\n"
    " const now=performance.now();\n"
    " return distanceTrial===null&&motion===null&&motionReady()&&!releaseZero&&\n"
    "  distanceSample(latestTel)&&distanceZero(latestTel)&&distanceStill!==null&&distanceStill.span>=100&&\n"
    "  now-distanceStill.rx+latestTel.stm_age_ms<250;\n"
    "}\n"
    "function distanceStartExpired(){\n"
    " return distanceTrial!==null&&distanceTrial.phase==='RUNNING'&&distanceTrial.first_goal_sent_ms===null&&\n"
    "  performance.now()-distanceTrial.started_ms>=200;\n"
    "}\n"
    "function distanceStart(){\n"
    " distanceTrial={goal_mm:distanceGoal,boot_id:boot,control_id:controlId,arm_seq:distanceArmSeq,\n"
    "  phase:'RUNNING',started_ms:performance.now(),first_goal_sent_ms:null,baseline:distancePoint(latestTel),\n"
    "  accepted_seqs:[],samples:[],samples_dropped:0,cutoff:null,final:null};\n"
    " distanceRuns.push(distanceTrial);if(distanceRuns.length>16){distanceRuns.shift();++distanceRunsDropped;}\n"
    "}\n"
    "function distanceObserve(r){\n"
    " if(!distanceSample(r)){\n"
    "  distanceStill=null;\n"
    "  if(distanceTrial!==null&&distanceTrial.phase==='RUNNING'){\n"
    "   distanceInterrupt('ENCODER_OR_ARM_INVALID');stopLocal(true);\n"
    "  }\n"
    "  return;\n"
    " }\n"
    " if(distanceTrial!==null&&distanceTrial.phase==='RUNNING'&&distanceTrial.first_goal_sent_ms===null&&\n"
    "    (!distanceZero(r)||r.left_count!==distanceTrial.baseline.left_count||r.right_count!==distanceTrial.baseline.right_count)){\n"
    "  distanceInterrupt('START_NOT_STILL');stopLocal(true);return;\n"
    " }\n"
    " const now=performance.now(),old=distanceStill;\n"
    " const generation=old===null?1:(r.tel_count-old.tel_count)>>>0;\n"
    " if(old===null||generation!==0){\n"
    "  const step=old===null?0:(r.encoder_t_ms-old.encoder_t_ms)>>>0;\n"
    "  const stmStep=old===null?0:(r.stm_t_ms-old.stm_t_ms)>>>0;\n"
    "  const continuous=old!==null&&generation<2147483648&&step>0&&step<=500&&stmStep>0&&stmStep<=500&&now-old.rx<250;\n"
    "  const same=continuous&&distanceZero(r)&&old.zero&&r.left_count===old.left&&r.right_count===old.right;\n"
    "  distanceStill={tel_count:r.tel_count,encoder_t_ms:r.encoder_t_ms,stm_t_ms:r.stm_t_ms,rx:now,\n"
    "   left:r.left_count,right:r.right_count,zero:distanceZero(r),span:same?old.span+step:0};\n"
    "  if(old!==null&&!continuous&&distanceTrial!==null&&distanceTrial.phase==='RUNNING'){\n"
    "   distanceInterrupt('ENCODER_OR_TEL_DISCONTINUITY');stopLocal(true);return;\n"
    "  }\n"
    "  if(distanceTrial!==null){\n"
    "   distanceTrial.samples.push(distancePoint(r));\n"
    "   if(distanceTrial.samples.length>240){distanceTrial.samples.shift();++distanceTrial.samples_dropped;}\n"
    "   if(distanceTrial.phase!=='RUNNING'&&distanceTrial.phase!=='STILL_OBSERVED')distanceTrial.final=distancePoint(r);\n"
    "   if(distanceTrial.phase==='STILL_OBSERVED'&&\n"
    "      (r.left_count!==distanceTrial.final.left_count||r.right_count!==distanceTrial.final.right_count))\n"
    "    distanceTrial.post_still_count_changed=true;\n"
    "  }\n"
    " }\n"
    " // ACK may arrive after its TEL. Recheck the latest TEL when its seq becomes known.\n"
    " if(distanceTrial!==null&&distanceTrial.phase==='RUNNING'&&r.reason==='DISTANCE_REACHED'&&\n"
    "    r.state==='ARMED'&&r.vx_mmps===0&&r.w_mradps===0&&r.left_pwm===0&&r.right_pwm===0&&\n"
    "    distanceTrial.accepted_seqs.includes(r.last_seq)){\n"
    "  distanceTrial.phase='CUTOFF';distanceTrial.cutoff=distancePoint(r);\n"
    "  distanceTrial.stop_reason='DISTANCE_REACHED';distanceTrial.final=distancePoint(r);\n"
    "  stopLocal(true);\n"
    " }\n"
    " if(distanceTrial!==null&&distanceTrial.phase==='CUTOFF'&&distanceStill!==null&&distanceStill.span>=200){\n"
    "  distanceTrial.phase='STILL_OBSERVED';distanceTrial.final=distancePoint(r);\n"
    " }\n"
    "}\n"
    "function distanceUpdate(){\n"
    " const choose=connected()&&!intent&&pending===null&&offer!==null&&offer.phase==='IDLE';\n"
    " for(const button of distanceButtons){\n"
    "  button.disabled=!choose;\n"
    "  button.textContent=(Number(button.id.slice(9))===distanceGoal?'● ':'')+(Number(button.id.slice(9))/10)+' cm';\n"
    " }\n"
    " const held=motion!==null&&motion.distance_mm>0;\n"
    " distanceButton.disabled=!held&&!distanceReady();\n"
    " byId('distance_report').disabled=intent||distanceRuns.length===0;\n"
    " distanceHint.textContent=distanceTrial===null?\n"
    "  (distanceReady()?'거리 '+distanceGoal/10+' cm · 누르는 동안 실행':'거리 '+distanceGoal/10+' cm · ARM 후 정지 상태 확인 대기'):\n"
    "  distanceTrial.phase==='RUNNING'?'거리 '+distanceTrial.goal_mm/10+' cm 실행 중 · 놓으면 중단':\n"
    "  distanceTrial.phase==='CUTOFF'?'목표 count 도달·출력 차단 · 정지 관측 중 · 다음 시험은 새 ARM':\n"
    "  distanceTrial.phase==='STILL_OBSERVED'?(distanceTrial.post_still_count_changed?\n"
    "   '정지 관측 뒤 count 변경 · 기록과 실측 구간 확인 필요':'정지 TEL 관측 · 좌우 링크 실측 필요 · 다음 시험은 새 ARM'):\n"
    "  '거리 시험 중단 ('+distanceTrial.stop_reason+') · 다음 시험은 새 ARM';\n"
    "}\n"
    "function distanceReport(){\n"
    " return {version:1,kind:'airborne_distance_trials',coefficient_mm_per_count:'1687/19500',\n"
    "  note:'TEL baseline/cutoff/final observations; measure actual left/right link travel separately',runs_dropped:distanceRunsDropped,runs:distanceRuns};\n"
    "}\n"
    "window.g6DistanceObserve={report:()=>JSON.stringify(distanceReport(),null,2)};\n"
    "async function copyDistanceReport(){\n"
    " if(intent||distanceRuns.length===0)return;\n"
    " const text=window.g6DistanceObserve.report(),field=byId('distance_data'),status=byId('distance_copy_status');\n"
    " field.hidden=true;status.textContent='거리 기록 복사 중';\n"
    " if(window.isSecureContext&&navigator.clipboard&&typeof navigator.clipboard.writeText==='function'){\n"
    "  try{\n"
    "   await navigator.clipboard.writeText(text);\n"
    "   status.textContent='거리 기록 복사 완료 · 채팅에 붙여넣으세요';return;\n"
    "  }catch(error){/* HTTP or permission restrictions: try selected-text copy below. */}\n"
    " }\n"
    " // A delayed permission failure must not steal focus from a new motion session.\n"
    " if(intent){status.textContent='복사 실패 · 정지 후 다시 눌러주세요';return;}\n"
    " field.value=text;field.hidden=false;field.focus({preventScroll:true});field.select();\n"
    " field.setSelectionRange(0,text.length);\n"
    " let copied=false;\n"
    " // Compatibility path for the robot's plain HTTP page; browser support varies.\n"
    " try{copied=document.execCommand('copy');}catch(error){/* Leave all text selected. */}\n"
    " if(copied){\n"
    "  field.hidden=true;byId('distance_report').focus({preventScroll:true});\n"
    "  status.textContent='거리 기록 복사 완료 · 채팅에 붙여넣으세요';\n"
    " }else{\n"
    "  status.textContent='자동 복사 실패 · 아래 전체 선택된 기록을 Ctrl+C 또는 복사 메뉴로 복사하세요';\n"
    " }\n"
    "}\n"
    "byId('distance_report').onclick=copyDistanceReport;\n"
    "for(const button of distanceButtons)button.onclick=()=>{\n"
    " if(button.disabled)return;distanceGoal=Number(button.id.slice(9));updateButtons();\n"
    "};\n"
    "\n"
    "// Read-only dashboard: no command/state mutations or control timer changes.\n"
    "const dashboardElements=Object.fromEntries(['feedback_state','feedback_summary','robot_summary','robot_reason',\n"
    " 'left_pwm_value','right_pwm_value','left_cps_value','right_cps_value','left_count_value','right_count_value',\n"
    " 'vx_value','w_value','tel_age_value','encoder_state'].map(id=>[id,byId(id)]));\n"
    "function dashboardText(id,value){\n"
    " const element=dashboardElements[id],text=String(value);\n"
    " if(element.textContent!==text)element.textContent=text;\n"
    "}\n"
    "function renderDashboard(){\n"
    " const now=performance.now(),r=latestTel;\n"
    " const online=socket!==null&&socket.readyState===WebSocket.OPEN&&boot!==null;\n"
    " const hasTel=online&&r!==null&&r.source==='STM_UART';\n"
    " const age=hasTel?r.stm_age_ms+Math.max(0,now-latestTelAt):null;\n"
    " // Match the existing control TEL budget; this display does not grant control.\n"
    " const fresh=hasTel&&r.stm_connected&&!r.stm_stale&&age<250;\n"
    " const encoder=fresh&&r.encoder_valid;\n"
    " const controlFresh=online&&offer!==null&&now-offerAt<200;\n"
    " let label='연결 대기 · 실제 정지 확인',tone='warn',detail='새 STM 데이터를 기다립니다.';\n"
    " if(online&&r&&r.startup_state==='MONITOR'){\n"
    "  label='LiDAR 통신 시험 · 조종 비활성';detail='STM UART 꺼짐 · 스캔은 RViz에서 확인';\n"
    " }else if(online&&!hasTel)label='STM TEL 수신 대기';\n"
    " else if(hasTel&&!fresh){label='TEL 지연 · 현재 동작 확인 필요';detail='요약값 표시 보류 · 진단 JSON은 마지막 수신값입니다.';}\n"
    " else if(fresh){\n"
    "  detail='STM '+r.state+' / '+r.reason;\n"
    "  if(r.state==='FAULT'){label='FAULT · 제어 불가';tone='bad';}\n"
    "  else if((pending&&pending.cmd==='DISARM')||(offer&&offer.phase==='STOPPING'))label='DISARM 확인 중';\n"
    "  else if(!controlFresh)label='제어 상태 지연 · 입력 조건 확인';\n"
    "  else if(offer.phase==='BLOCKED')label='제어 차단 · 상태 확인';\n"
    "  else if(r.state==='DISARMED'&&(r.left_pwm!==0||r.right_pwm!==0)){label='DISARMED 출력 불일치 · 실제 상태 확인';tone='bad';}\n"
    "  else if(r.left_pwm!==0||r.right_pwm!==0){label='모터 출력 중';tone='good';}\n"
    "  else if(!encoder)label=r.state+' · 엔코더 미확인';\n"
    "  else if(r.left_cps!==0||r.right_cps!==0)label='출력 0 · 엔코더 변화 중';\n"
    "  else if(r.state==='DISARMED'){label='DISARMED · PWM/CPS 0';tone='good';}\n"
    "  else if(slowRun&&slowRun.stage==='REST'&&slowRun.rest<4){label='ARMED · 정지 표본 대기';}else if(motionReady()){label='ARMED · 방향 입력 가능';tone='good';}\n"
    "  else label='ARMED · 제어 조건 확인 중';\n"
    " }\n"
    " dashboardText('robot_summary',label);dashboardText('robot_reason',detail);\n"
    " dashboardElements.feedback_summary.className='summary '+tone;\n"
    " dashboardText('feedback_state',fresh?'새 TEL 수신':hasTel?'TEL 지연':'수신 대기');\n"
    " dashboardElements.feedback_state.className='badge '+(fresh?'good':'warn');\n"
    " for(const side of ['left','right']){\n"
    "  dashboardText(side+'_pwm_value',fresh?(r[side+'_pwm']/10).toFixed(1):'—');\n"
    "  dashboardText(side+'_cps_value',encoder?r[side+'_cps']:'—');\n"
    "  // Keep signed int64 counts as strings, never convert them to Number.\n"
    "  dashboardText(side+'_count_value',encoder?r[side+'_count']:'—');\n"
    " }\n"
    " dashboardText('vx_value',fresh?r.vx_mmps:'—');dashboardText('w_value',fresh?r.w_mradps:'—');\n"
    " dashboardText('tel_age_value',age===null?'TEL 나이 —':'TEL 나이 약 '+Math.floor(age)+' ms (수신 후 경과 포함)');\n"
    " dashboardText('encoder_state',!fresh?'엔코더 미확인':encoder?'엔코더 유효':'엔코더 데이터 무효');\n"
    " link.className='status-item '+(online?'good':'warn');\n"
    " stm.className='status-item '+(fresh?(r.state==='FAULT'?'bad':'good'):'warn');\n"
    " startup.className='status-item '+(online&&r&&r.startup_state==='READY'?'good':'warn');\n"
    " control.className='status-item '+(controlFresh?(offer.phase==='BLOCKED'?'bad':'good'):'warn');\n"
    "}\n"
    "function refreshDashboard(){\n"
    " // Display failures must not prevent command cancellation or stop handling.\n"
    " try{renderDashboard();}catch(error){/* Control remains independent of the dashboard. */}\n"
    "}\n"
    "function dashboardTick(){refreshDashboard();setTimeout(dashboardTick,250);}\n"
    "\n"
    "// A single straight run per explicit ARM. The ordinary controls keep their own path.\n"
    "const [slowMode,slowDir,slowLevel]=['slow_mode','slow_dir','slow_level'].map(byId);\n"
    "slowMode.value='manual';\n"
    "slowDir.value=slowLevel.value='';\n"
    "let slowRun=null;\n"
    "function slowConfig(){\n"
    " const mode=slowMode.value;\n"
    " if(!['start','reduce'].includes(mode)||!['1','-1'].includes(slowDir.value)||\n"
    "    !['34','40','50','60','67','80'].includes(slowLevel.value))return null;\n"
    " return {mode,sign:Number(slowDir.value),level:Number(slowLevel.value)};\n"
    "}\n"
    "function slowSelected(){return slowRun!==null||slowMode.value!=='manual';}\n"
    "function slowEditable(){\n"
    " return connected()&&!intent&&!pending&&!armWait&&offer&&offer.phase==='IDLE'&&!offer.zero_only&&\n"
    "  performance.now()-offerAt<200&&latestTel&&latestTel.state==='DISARMED'&&distanceZero(latestTel)&&\n"
    "  latestTel.startup_state==='READY'&&latestTel.stm_connected&&latestTel.stm_age_ms+performance.now()-latestTelAt<250;\n"
    "}\n"
    "function slowCanArm(){\n"
    " return !slowSelected()||(!slowRun&&!!slowConfig()&&!!slowEditable()&&latestTel.encoder_valid);\n"
    "}\n"
    "function slowPwm(v){\n"
    " const right=Math.trunc(Math.abs(v)*150/100);\n"
    " const left=Math.floor((right*(v>0?960:930)+500)/1000);\n"
    " return [Math.sign(v)*left,Math.sign(v)*right];\n"
    "}\n"
    "function slowRender(){\n"
    " const a=slowRun, selected=slowSelected(), done=!!a&&a.stage==='END';\n"
    " const edit=!!slowEditable(), cfg=a||slowConfig();\n"
    " slowMode.disabled=!edit||!!a;\n"
    " slowDir.disabled=slowLevel.disabled=slowMode.disabled||!selected;\n"
    " byId('slow_panel').hidden=!selected;\n"
    " byId('slow_done').hidden=!done;\n"
    " byId('slow_reset').disabled=!done||!edit;\n"
    " byId('slow_report').disabled=!done||intent;\n"
    " byId('manual_grid').hidden=byId('manual_help').hidden=byId('manual_limits').hidden=selected;\n"
    " if(!selected)return;\n"
    " if(!slowCanArm())arm.disabled=true;\n"
    " for(const b of [...pointerButtons,...distanceButtons])b.disabled=true;\n"
    " distanceHint.textContent='저속 시험 중에는 거리 시험을 사용할 수 없습니다.';\n"
    " const down=slowMode.value==='reduce';\n"
    " const key=cfg&&cfg.sign===1?'W':'S';\n"
    " const v=cfg&&cfg.sign*cfg.level;\n"
    " const plan=cfg?(cfg.mode==='reduce'?'먼저 '+(100*cfg.sign)+' → ':'바로 ')+v+' mm/s 요청\\n예상 PWM 좌 / 우  '+\n"
    "  slowPwm(v).map(x=>(x/10).toFixed(1)+'%').join(' / '):\n"
    "  (down?'먼저 ±100 mm/s로 출발합니다. ':'')+'방향과 요청 크기를 선택하세요.';\n"
    " byId('slow_plan').textContent=plan;\n"
    " motionHint.textContent=!a?(!cfg?'선택 전 ARM 잠금':'ARM 후 정지 표본 4개를 기다리세요.'):\n"
    "  done?(a.zeroAck?'0 요청 응답 수신':'시험 중단 · '+a.events[a.events.length-1].why)+' · 정지와 DISARMED 확인':\n"
    "  a.stage==='REST'?(a.rest>=4&&motionReady()?key+' 한 키만 누르는 동안 시험 · Space로 해제':'정지 확인 '+Math.min(4,a.rest)+'/4'):\n"
    "  a.stage==='RELEASE'?'키 해제 · 0 요청 응답 대기':\n"
    "  a.stage==='HIGH'?'기준 출력 · 양쪽 회전 확인 중':'목표 출력 · 최대 2초';\n"
    "}\n"
    "for(const el of [slowMode,slowDir,slowLevel])el.onchange=()=>{\n"
    " if(armWait)cancelArmWait('선택 변경 · 수동 ARM 필요');\n"
    " if(intent){stopLocal(true);return;}\n"
    " if(el===slowMode)slowDir.value=slowLevel.value='';\n"
    " updateButtons();\n"
    "};\n"
    "byId('slow_report').onclick=()=>{\n"
    " if(!slowRun||slowRun.stage!=='END'||intent)return;\n"
    " const box=byId('slow_data');\n"
    " box.value=JSON.stringify(slowRun,null,2);box.hidden=false;box.select();\n"
    "};\n"
    "byId('slow_reset').onclick=()=>{\n"
    " if(!slowRun||slowRun.stage!=='END'||!slowEditable())return;\n"
    " slowRun=null;slowMode.value='manual';slowDir.value=slowLevel.value='';\n"
    " byId('slow_data').hidden=true;byId('slow_data').value='';updateButtons();\n"
    "};\n"
    "function slowStage(stage,why){\n"
    " slowRun.stage=stage;\n"
    " slowRun.changed=performance.now();\n"
    " slowRun.seen=false;\n"
    " slowRun.events.push({ms:slowRun.changed,stage,why});\n"
    "}\n"
    "function slowFinish(why){\n"
    " if(slowRun&&slowRun.stage!=='END')slowStage('END',why);\n"
    "}\n"
    "function slowAbort(why){slowFinish(why);stopLocal(true);return false;}\n"
    "function slowStart(){\n"
    " slowRun={...slowConfig(),boot,session,started:performance.now(),events:[],samples:[],sent:[],\n"
    "  rest:0,rolling:0,firstHigh:null};\n"
    " slowStage('REST','arm');\n"
    "}\n"
    "function slowLast(a){return a.samples[a.samples.length-1];}\n"
    "function slowValue(a){return a.sign*(a.stage==='HIGH'?100:a.level);}\n"
    "// Check on the 20 ms control tick, on new TEL and before each send.\n"
    "// A duplicate TEL never extends the original receive deadline.\n"
    "function slowGuard(){\n"
    " const a=slowRun;\n"
    " if(!a)return slowMode.value==='manual'||slowAbort('unselected');\n"
    " const c=slowConfig(),now=performance.now(),last=slowLast(a);\n"
    " if(!c||c.mode!==a.mode||c.level!==a.level||c.sign!==a.sign||boot!==a.boot||session!==a.session)\n"
    "  return slowAbort('selection_changed');\n"
    " if(a.stage==='END')return false;\n"
    " if((last&&now-last.ms+last.age>=250)||(!last&&now-a.started>=1000))return slowAbort('feedback_timeout');\n"
    " if(a.stage==='REST'&&now-a.started>=10000)return slowAbort('rest_timeout');\n"
    " if(a.stage==='HIGH'&&now-a.changed>=1200)return slowAbort('not_rotating');\n"
    " if(a.stage==='LOW'&&now-a.changed>=2000)return slowAbort('trial_limit');\n"
    " if(motion&&(!['LOW','HIGH'].includes(a.stage)||!motion.keys||motion.keys.size!==1||\n"
    "    !motion.keys.has(a.sign===1?'KeyW':'KeyS')||motion.w!==0||motion.distance_mm!==0||\n"
    "    motion.vx!==slowValue(a)))return slowAbort('non_linear');\n"
    " return true;\n"
    "}\n"
    "function slowKeys(keys){\n"
    " const a=slowRun;\n"
    " if(!a)return slowAbort('unselected');\n"
    " if(!keys.size&&(a.stage==='HIGH'||a.stage==='LOW')){\n"
    "  slowStage('RELEASE','keyup');clearMotion();releaseZero=true;\n"
    " }else{\n"
    "  if(a.stage!=='REST'||keys.size!==1||!keys.has(a.sign===1?'KeyW':'KeyS'))return slowAbort('wrong_key');\n"
    "  if(!slowGuard())return;\n"
    "  if(a.rest<4||!motionReady())return slowAbort('not_stationary');\n"
    "  slowStage(a.mode==='start'?'LOW':'HIGH','keydown');\n"
    "  motion={keys,button:null,pointer:null,vx:slowValue(a),w:0,distance_mm:0};\n"
    " }\n"
    " sendCommand('CMD');updateButtons();\n"
    "}\n"
    "function slowObserve(r){\n"
    " const a=slowRun;\n"
    " if(!a||!intent||!controlId||!slowGuard())return;\n"
    " const prev=slowLast(a);\n"
    " // ARM ACK can arrive ahead of the first new STM frame. Only zero commands while waiting.\n"
    " if(!prev&&a.stage==='REST'&&r.state==='DISARMED'&&distanceZero(r))return;\n"
    " if(!distanceSample(r)||r.state!=='ARMED'||r.w_mradps!==0||r.reason!=='NONE')\n"
    "  return slowAbort('invalid_feedback');\n"
    " const row={ms:performance.now(),age:r.stm_age_ms,stage:a.stage,boot:r.boot_id,session,controlId,\n"
    "  arm:r.encoder_arm_seq,tel:r.tel_count,t:r.stm_t_ms,enc:r.encoder_t_ms,seq:r.last_seq,\n"
    "  v:r.vx_mmps,pwm:[r.left_pwm,r.right_pwm],cps:[r.left_cps,r.right_cps],\n"
    "  counts:[r.left_count,r.right_count],drop:r.drop,err:r.err};\n"
    " if(prev&&prev.tel===row.tel){\n"
    "  for(const k of ['t','enc','seq','v','pwm','cps','counts','drop','err'])\n"
    "   if(JSON.stringify(prev[k])!==JSON.stringify(row[k]))return slowAbort('conflict');\n"
    "  return;\n"
    " }\n"
    " a.samples.push(row);\n"
    " if(prev&&(row.tel!==prev.tel+1||row.t-prev.t<85||row.t-prev.t>115||\n"
    "    row.enc-prev.enc<80||row.enc-prev.enc>120||row.drop!==prev.drop||row.err!==prev.err))\n"
    "  return slowAbort('feedback_gap');\n"
    " if(row.pwm.some((x,i)=>x!==slowPwm(row.v)[i]))return slowAbort('pwm_mismatch');\n"
    " if(a.stage==='REST'){\n"
    "  if(row.v!==0)return slowAbort('command_mismatch');\n"
    "  a.rest=!distanceZero(r)?0:prev&&row.counts.every((x,i)=>x===prev.counts[i])?a.rest+1:1;\n"
    "  return;\n"
    " }\n"
    " if(a.stage==='RELEASE')return;\n"
    " const before=a.stage==='LOW'&&a.mode==='reduce'?100*a.sign:0;\n"
    " // Only tolerate a delayed echo of the previous step before the first matching TEL.\n"
    " if(row.v!==slowValue(a)){\n"
    "  if(row.v===before&&!a.seen&&row.ms-a.changed<250){\n"
    "   if(!before&&!distanceZero(r))return slowAbort('not_stationary');\n"
    "   return;\n"
    "  }\n"
    "  return slowAbort('command_mismatch');\n"
    " }\n"
    " a.seen=true;\n"
    " const delta=i=>BigInt(a.sign)*(BigInt(row.counts[i])-BigInt(prev.counts[i]));\n"
    " if(row.cps.some((x,i)=>x*a.sign<0||delta(i)<0n))return slowAbort('opposite_counts');\n"
    " if(a.stage==='HIGH'){\n"
    "  if(a.firstHigh===null)a.firstHigh=row.t;\n"
    "  const both=prev.v===row.v&&row.cps.every((x,i)=>x*a.sign>0&&delta(i)>0n);\n"
    "  a.rolling=both?a.rolling+1:0;\n"
    "  if(row.t-a.firstHigh>=500&&a.rolling>=3){\n"
    "   slowStage('LOW','both_rotating');motion.vx=slowValue(a);\n"
    "  }\n"
    " }\n"
    "}\n"
    "const DRIVE_KEY_TIMEOUT_MS=1200;\n"
    "function motionReady(){\n"
    " const now=performance.now();\n"
    " if(motion&&motion.keys){\n"
    "  for(const seenAt of motion.keys.values()){\n"
    "   if(now-seenAt>=DRIVE_KEY_TIMEOUT_MS)return false;\n"
    "  }\n"
    " }\n"
    " const age=now-latestTelAt;\n"
    " return connected()&&intent&&focused()&&controlId>0&&nextId<=4294967295&&\n"
    "  offer!==null&&offer.zero_only===false&&offer.phase==='ACTIVE'&&\n"
    "  offer.owner_session===session&&offer.control_id===controlId&&performance.now()-offerAt<200&&\n"
    "  latestTel!==null&&latestTel.source==='STM_UART'&&latestTel.startup_state==='READY'&&\n"
    "  latestTel.stm_connected&&!latestTel.stm_stale&&latestTel.stm_age_ms+age<250&&\n"
    "  latestTel.state==='ARMED'&&latestTel.command_age_ms+age<300&&\n"
    "  Math.abs(latestTel.vx_mmps)<=100&&Math.abs(latestTel.w_mradps)<=500&&\n"
    "  Math.abs(latestTel.left_pwm)<=200&&Math.abs(latestTel.right_pwm)<=200;\n"
    "}\n"
    "function clearMotion(){\n"
    " const old=motion;motion=null;releaseZero=false;\n"
    " if(old&&old.button){try{old.button.releasePointerCapture(old.pointer);}catch(error){/* already released */}}\n"
    "}\n"
        "const CURVE_KEYS=new Map([\n"
    " ['KeyQ','WA'],['KeyE','WD'],\n"
    " ['KeyZ','SA'],['KeyC','SD']\n"
    "]);\n"
    "function applyDriveKeys(keys){\n"
    " if(!motionReady()){stopLocal(true);return;}\n"
    " if(slowSelected())return slowKeys(keys);\n"
    " const curve=[...keys.keys()].find(code=>CURVE_KEYS.has(code));\n"
    " const pair=CURVE_KEYS.get(curve)||'';\n"
    " const held=k=>keys.has('Key'+k)||pair.includes(k);\n"
    " const w=held('W'),s=held('S'),a=held('A'),d=held('D');\n"
    " if(!keys.size||(curve&&keys.size>1)||(w&&s)||(a&&d)){\n"

    "  clearMotion();releaseZero=true;\n"
    " }else{\n"
    "  const vx=w?100:s?-100:0;\n"
    "  const turn=vx===0?500:250;\n"
    "  motion={keys,button:null,pointer:null,vx,w:a?turn:d?-turn:0,distance_mm:0};\n"
    " }\n"
    " sendCommand('CMD');updateButtons();\n"
    "}\n"
    "window.addEventListener('keydown',event=>{\n"
    " if(!event.isTrusted)return;\n"
    " const code=event.code;\n"
    " if(code==='Space'||code==='Escape'){\n"
    "  event.preventDefault();stopLocal(true);return;\n"
    " }\n"
    " if(event.ctrlKey||event.altKey||event.metaKey||event.shiftKey||event.isComposing||\n"
    "    code==='Tab'||event.target?.isContentEditable||\n"
    "    ['INPUT','TEXTAREA','SELECT'].includes(event.target?.tagName)){\n"
    "  if(motion&&motion.keys)stopLocal(true);\n"
    "  return;\n"
    " }\n"
    " if(!['KeyW','KeyA','KeyS','KeyD'].includes(code)&&!CURVE_KEYS.has(code))return;\n"
    " if(releaseZero||distanceTrial!==null||(motion&&!motion.keys)||!motionReady())return;\n"
    " event.preventDefault();\n"
    " const keys=motion?motion.keys:new Map();\n"
    " if(event.repeat){\n"
    "  if(keys.has(code))keys.set(code,performance.now());\n"
    "  return;\n"
    " }\n"
    " if(keys.has(code))return;\n"
    " keys.set(code,performance.now());\n"
    " applyDriveKeys(keys);\n"
    "});\n"
    "window.addEventListener('keyup',event=>{\n"
    " if(!event.isTrusted)return;\n"
    " if(event.code==='Space'){event.preventDefault();return;}\n"
    " if(!motion||!motion.keys||!motion.keys.has(event.code))return;\n"
    " event.preventDefault();\n"
    " if(!motionReady()){stopLocal(true);return;}\n"
    " motion.keys.delete(event.code);\n"
    " applyDriveKeys(motion.keys);\n"
    "});\n"
    "function beginMotion(event,name){\n"
    " if(slowSelected()){if(intent&&event.isTrusted)slowAbort('non_linear');return;}\n"
    " if(!event.isTrusted||event.button!==0||event.isPrimary===false||motion!==null||releaseZero||!motionReady())return;\n"
    " const distance=name==='distance_move';\n"
    " if(distance?!distanceReady():distanceTrial!==null)return;\n"
    " event.preventDefault();\n"
    " const button=byId(name),values=motionValues[name];\n"
    " motion={button,pointer:event.pointerId,vx:values[0],w:values[1],distance_mm:distance?distanceGoal:0};\n"
    " try{button.setPointerCapture(event.pointerId);}catch(error){stopLocal(true);return;}\n"
    " if(distance)distanceStart();\n"
    " sendCommand('CMD');updateButtons();\n"
    "}\n"
    "function endMotion(event){\n"
    " if(motion===null||event.pointerId!==motion.pointer)return;\n"
    " if(motion.distance_mm>0){distanceInterrupt('BUTTON_RELEASE');stopLocal(true);return;}\n"
    " clearMotion();releaseZero=true;\n"
    " // If a CMD is pending, retain zero intent until its ACK and a fresh ticket.\n"
    " sendCommand('CMD');updateButtons();\n"
    "}\n"
    "function cancelMotion(event){\n"
    " if(motion!==null&&event.pointerId===motion.pointer)stopLocal(true);\n"
    "}\n"
    "function moveMotion(event){\n"
    " if(motion===null||event.pointerId!==motion.pointer)return;\n"
    " const r=motion.button.getBoundingClientRect();\n"
    " if((event.pointerType==='mouse'&&(event.buttons&1)===0)||\n"
    "    event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)endMotion(event);\n"
    "}\n"
    "// Best-effort transit budget; ESP still enforces its own 150 ms expiry.\n"
    "const TICKET_SEND_MARGIN_MS=50;\n"
    "const ARM_WAIT_MS=200;\n"
    "const u32=v=>Number.isInteger(v)&&v>=0&&v<=4294967295;\n"
    "const cmds=['PING','DISARM','ARM','CMD'];\n"
    "const resultLabels={OK:'응답 확인',TIMEOUT:'응답 시간 초과',STM_ERROR:'STM 명령 거부',\n"
    " TX_ERROR:'UART 송신 실패',RX_ERROR:'UART 수신 실패',QUEUE_EXPIRED:'대기 시간 초과',\n"
    " BOOT_MISMATCH:'ESP 부팅 식별값 불일치',UNSUPPORTED:'미지원 명령',SEQ_EXHAUSTED:'UART 번호 소진',\n"
    " FORMAT_ERROR:'송신 형식 오류',CONNECTION_CLOSED:'요청 연결 종료',CANCELLED:'취소됨',STOP_UNCONFIRMED:'정지 확인 실패'};\n"
    "const noticeLabels={QUEUED:'ESP 접수 · STM 응답 확인 중',BAD_FORMAT:'명령 형식 오류',BOOT_MISMATCH:'ESP 부팅 식별값 불일치',\n"
    " STARTUP_PENDING:'부팅 확인 진행 중',DUPLICATE:'이미 접수한 요청 번호',RATE_LIMIT:'요청 간격이 너무 짧음',\n"
    " BUSY:'다른 요청 처리 중',QUEUE_FULL:'요청 큐 사용 불가',TICKET_REJECTED:'ticket 불일치 또는 만료',NOT_READY:'ARM 조건 미충족',BAD_INPUT:'허용하지 않는 입력'};\n"
    "function ownKey(obj,key){return Object.prototype.hasOwnProperty.call(obj,key);}\n"
    "function focused(){return !document.hidden&&document.hasFocus();}\n"
    "function connected(){return socket!==null&&socket.readyState===WebSocket.OPEN&&boot!==null&&startupFinished;}\n"
    "function ticketFor(purpose){return offer!==null&&offer.purpose===purpose&&offer.ticket>0&&offer.ticket!==usedTicket&&\n"
    " performance.now()<ticketDeadline&&performance.now()-offerAt<200;}\n"
    "function armReady(){return connected()&&nextId<=4294967295&&pending===null&&!intent&&focused()&&\n"
    " offer!==null&&offer.phase==='IDLE'&&offer.purpose==='ARM'&&offer.ticket>0&&performance.now()-offerAt<200;}\n"
    "function cancelArmWait(message){\n"
    " if(armWait===null)return;clearTimeout(armWait.timer);armWait=null;\n"
    " if(message)notice.textContent=message;\n"
    "}\n"
    "function requestArm(){\n"
    " if(armWait!==null||!armReady())return;\n"
    " if(!slowCanArm())return;\n"
    " if(ticketFor('ARM')){sendCommand('ARM');return;}\n"
    " // One bounded manual click, cancelled before any eventual send. Never a retry.\n"
    " const wait={ws:socket,boot,session,until:performance.now()+ARM_WAIT_MS,timer:null};armWait=wait;\n"
    " notice.textContent='ARM 준비 확인 중';\n"
    " wait.timer=setTimeout(()=>{\n"
    "  if(armWait!==wait)return;cancelArmWait('ARM 준비 시간 초과 · 다시 눌러주세요');updateButtons();\n"
    " },ARM_WAIT_MS);updateButtons();\n"
    "}\n"
    "function tryWaitingArm(){\n"
    " const wait=armWait;if(wait===null)return;\n"
    " if(socket!==wait.ws||boot!==wait.boot||session!==wait.session||performance.now()>=wait.until||!armReady()){\n"
    "  cancelArmWait('ARM 준비 대기 취소 · 다시 눌러주세요');return;\n"
    " }\n"
    " if(ticketFor('ARM')){cancelArmWait();sendCommand('ARM');}\n"
    "}\n"
    "function updateButtons(){\n"
    " clearTimeout(buttonTimer);buttonTimer=null;\n"
    " const ready=connected()&&nextId<=4294967295;\n"
    " ping.disabled=!ready||pending!==null||armWait!==null||intent||(offer!==null&&!['IDLE','BLOCKED'].includes(offer.phase))||performance.now()<nextPingAt;\n"
    " disarm.disabled=!ready||(pending!==null&&pending.cmd==='DISARM');\n"
    " arm.disabled=armWait!==null||!armReady();\n"
    " distanceUpdate();\n"
    " const canMove=motionReady()&&!releaseZero&&distanceTrial===null;\n"
    " for(const button of motionButtons)button.disabled=!canMove||(motion!==null&&motion.button!==button);\n"
    " const keys=motion&&motion.keys;\n"
    " motionHint.textContent=offer&&offer.zero_only?'속도 0 전용 · 방향 입력 비활성':\n"
    "  releaseZero?'속도 0 응답 대기':\n"
    "  keys?'입력 '+[...keys.keys()].map(k=>k.slice(-1)).join('+')+' · Space로 제어 해제':\n"
    "  motion?'누르는 동안 명령 전송 · 놓으면 속도 0':\n"
    "  canMove?'WASD · 곡선 Q/E/Z/C · 방향 버튼':'ARM 후 ACTIVE에서 방향 입력 가능';\n"
    " slowRender();\n"
    " let refreshAt=Infinity;\n"
    " if(ready&&pending===null&&performance.now()<nextPingAt)refreshAt=nextPingAt;\n"
    " if(!arm.disabled)refreshAt=Math.min(refreshAt,offerAt+200);\n"
    " if(Number.isFinite(refreshAt))buttonTimer=setTimeout(updateButtons,Math.max(1,Math.ceil(refreshAt-performance.now())));\n"
    " refreshDashboard();\n"
    "}\n"
    "function clearPending(){clearTimeout(commandTimer);commandTimer=null;pending=null;}\n"
    "function resetControl(){\n"
    " slowFinish('connection_reset');\n"
    " distanceReset();cancelArmWait();clearMotion();latestTel=null;latestTelAt=0;\n"
    " intent=false;controlId=0;offer=null;usedTicket=0;ticketDeadline=0;\n"
    " clearTimeout(controlTimer);controlTimer=null;\n"
    "}\n"
    "function stopLocal(sendStop){\n"
    " slowFinish('page_stop');\n"
    " distanceInterrupt('CONTROL_STOP');\n"
    " cancelArmWait('ARM 준비 대기 취소 · 수동 ARM 필요');\n"
    " const wasIntent=intent;intent=false;clearMotion();controlId=0;clearTimeout(controlTimer);controlTimer=null;\n"
    " if(wasIntent&&sendStop&&connected())sendCommand('DISARM');\n"
    " updateButtons();\n"
    "}\n"
    "function sendCommand(cmd){\n"
    " if(!cmds.includes(cmd))return;\n"
    " updateButtons();\n"
    " if(cmd==='PING'&&ping.disabled)return;\n"
    " if(cmd==='ARM'&&(arm.disabled||!ticketFor('ARM')))return;\n"
    " if(cmd==='ARM'&&slowSelected())slowStart();\n"
    " if(cmd==='DISARM'&&disarm.disabled)return;\n"
    " if(cmd==='CMD'&&distanceStartExpired()){distanceInterrupt('START_WAIT_TIMEOUT');stopLocal(true);return;}\n"
    " if(cmd==='CMD'&&(!connected()||!intent||pending!==null||!focused()||!ticketFor('CMD')||\n"
    "   performance.now()<nextCmdAt||!offer||!['ZERO_PENDING','ACTIVE'].includes(offer.phase)||offer.owner_session!==session||offer.control_id!==controlId||controlId===0||nextId>4294967295))return;\n"
    " if(cmd==='CMD'&&!slowGuard())return;\n"
    " if(cmd==='DISARM'){\n"
    "  slowFinish('disarm');\n"
    "  distanceInterrupt('DISARM');cancelArmWait();clearMotion();\n"
    "  intent=false;controlId=0;clearTimeout(controlTimer);controlTimer=null;\n"
    "  if(pending)ignoredThrough=Math.max(ignoredThrough,pending.id);\n"
    "  clearPending();\n"
    " }\n"
    " const ws=socket;\n"
    " const p={id:nextId++,cmd,boot,session,controlId:cmd==='CMD'?controlId:0};\n"
    " let text=cmd+',boot_id='+boot+',request_id='+p.id;\n"
    " if(cmd==='ARM'||cmd==='CMD'){\n"
    "  if(cmd==='CMD')text+=',control_id='+controlId;\n"
    "  text+=',ticket='+offer.ticket;usedTicket=offer.ticket;\n"
    "  if(cmd==='CMD'){\n"
    "   if(motion!==null&&!motionReady()){stopLocal(true);return;}\n"
    "   const move=motion!==null&&!releaseZero&&motionReady();\n"
    "   const vx=move?motion.vx:0,w=move?motion.w:0;\n"
    "   p.releaseZero=releaseZero;p.distance_mm=move?(motion.distance_mm||0):0;\n"
    "   text+=',vx_mmps='+vx+',w_mradps='+w;\n"
    "   if(p.distance_mm>0)text+=',distance_mm='+p.distance_mm;\n"
    "   nextCmdAt=performance.now()+80;\n"
    "  }else{distanceReset();clearMotion();intent=true;controlId=0;nextCmdAt=0;}\n"
    " }\n"
    " pending=p;nextPingAt=performance.now()+500;\n"
    " notice.textContent='브라우저 송신 · ESP 접수 확인 전';result.textContent=cmd+' 요청 '+p.id+': 결과 대기';\n"
    " commandTimer=setTimeout(()=>{\n"
    "  if(socket!==ws||pending!==p)return;\n"
    "  ignoredThrough=Math.max(ignoredThrough,p.id);clearPending();\n"
    "  result.textContent=cmd+' 요청 '+p.id+': 결과 확인 불가 · 브라우저 대기 시간 초과';\n"
    "  if(cmd==='ARM'||cmd==='CMD')stopLocal(true);\n"
    "  updateButtons();\n"
    " },cmd==='ARM'||cmd==='CMD'?400:3000);\n"
    " try{ws.send(text);}catch(error){disconnect(ws,'명령 송신 실패');return;}\n"
    " if(slowRun&&(slowRun.stage!=='END'||(cmd==='DISARM'&&!slowRun.closed))){slowRun.sent.push({ms:performance.now(),text});if(cmd==='DISARM')slowRun.closed=true;}\n"
    " if(p.distance_mm>0&&distanceTrial!==null&&distanceTrial.first_goal_sent_ms===null)\n"
    "  distanceTrial.first_goal_sent_ms=performance.now();\n"
    " if(intent&&controlTimer===null)controlTimer=setTimeout(controlTick,20);\n"
    " updateButtons();\n"
    "}\n"
    "function controlTick(){\n"
    " controlTimer=null;\n"
    " if(!intent)return;\n"
    " if(!slowGuard())return;\n"
    " if(distanceStartExpired()){distanceInterrupt('START_WAIT_TIMEOUT');stopLocal(true);return;}\n"
    " if(!focused()||(motion!==null&&!motionReady())){stopLocal(true);return;}\n"
    " if(!offer||performance.now()-offerAt>=200){disconnect(socket,'제어 상태 수신 시간 초과');return;}\n"
    " if(offer.owner_session===session&&['ZERO_PENDING','ACTIVE'].includes(offer.phase)&&\n"
    "    controlId>0&&performance.now()>=nextCmdAt)sendCommand('CMD');\n"
    " if(intent&&controlTimer===null)controlTimer=setTimeout(controlTick,20);\n"
    "}\n"
    "function validControl(r){\n"
    " if(!r||r.kind!=='control_state'||!u32(r.boot_id)||!u32(r.session_id)||r.session_id===0||\n"
    " !u32(r.owner_session)||!u32(r.control_id)||!u32(r.ticket)||!u32(r.ttl_ms)||typeof r.zero_only!=='boolean'||\n"
    " !['IDLE','ARM_PENDING','ZERO_PENDING','ACTIVE','STOPPING','BLOCKED'].includes(r.phase)||\n"
    " !['NONE','ARM','CMD'].includes(r.purpose))return false;\n"
    " if((r.owner_session===0)!==(r.control_id===0))return false;\n"
    " if(['IDLE','STOPPING','BLOCKED'].includes(r.phase)&&r.owner_session!==0)return false;\n"
    " if(['ARM_PENDING','ZERO_PENDING','ACTIVE'].includes(r.phase)&&r.owner_session===0)return false;\n"
    " if(r.purpose==='NONE')return r.ticket===0&&r.ttl_ms===0;\n"
    " if(r.ticket===0||r.ttl_ms===0||r.ttl_ms>150)return false;\n"
    " return r.purpose==='ARM'?r.phase==='IDLE':\n"
    "  ['ZERO_PENDING','ACTIVE'].includes(r.phase)&&r.owner_session===r.session_id;\n"
    "}\n"
    "function handleControl(r){\n"
    " if(boot===null||r.boot_id!==boot||(session!==null&&r.session_id!==session))return;\n"
    " if(armWait!==null&&performance.now()-offerAt>=200)cancelArmWait('제어 상태 수신 지연 · 수동 ARM 필요');\n"
    " if(offer!==null&&offer.zero_only!==r.zero_only){disconnect(socket,'제어 mode 변경 · 새 연결 필요');return;}\n"
    " session=r.session_id;\n"
    " const deadline=performance.now()+Math.max(0,r.ttl_ms-TICKET_SEND_MARGIN_MS);\n"
    " ticketDeadline=offer&&offer.ticket===r.ticket?Math.min(ticketDeadline,deadline):deadline;\n"
    " offer=r;offerAt=performance.now();\n"
    " control.textContent=latestTel&&latestTel.startup_state==='MONITOR'?'수신 전용 · 조종 비활성':\n"
    "  '제어 상태 · '+r.phase+(r.zero_only?' · 속도 0 전용':' · 방향 입력 모드');\n"
    " if(intent&&(['STOPPING','BLOCKED'].includes(r.phase)||(r.phase==='IDLE'&&controlId>0)))stopLocal(false);\n"
    " if(intent&&controlId>0&&(r.owner_session!==session||r.control_id!==controlId))stopLocal(true);\n"
    " tryWaitingArm();\n"
    " updateButtons();\n"
    "}\n"
    "function validNotice(r){\n"
    " if(!r||r.kind!=='command_notice'||!u32(r.boot_id)||!u32(r.session_id)||!ownKey(noticeLabels,r.reason))return false;\n"
    " const identified=u32(r.request_id)&&r.request_id>0&&cmds.includes(r.cmd);\n"
    " if(r.stage==='ACCEPTED')return identified&&r.session_id>0&&r.reason==='QUEUED';\n"
    " return r.stage==='REJECTED'&&r.reason!=='QUEUED'&&(r.reason==='BAD_FORMAT'?r.request_id===null&&r.cmd===null:identified);\n"
    "}\n"
    "function handleNotice(r){\n"
    " if(boot===null||r.boot_id!==boot||(session!==null&&r.session_id!==session))return;\n"
    " if(r.stage==='ACCEPTED'&&r.request_id<=ignoredThrough)return;\n"
    " if(r.request_id!==null)nextId=Math.max(nextId,r.request_id+1);\n"
    " notice.textContent=(r.cmd===null?'명령':r.cmd+' 요청 '+r.request_id)+': '+\n"
    "  (r.stage==='ACCEPTED'?'접수됨 · ':'거부됨 · ')+noticeLabels[r.reason]+' ('+r.reason+')';\n"
    " if(pending&&r.request_id===pending.id&&r.cmd===pending.cmd){\n"
    "  if(r.stage==='ACCEPTED'){pending.accepted=true;pending.session=r.session_id;}\n"
    "  else if(!pending.accepted){\n"
    "   const wasControl=['ARM','CMD'].includes(pending.cmd);\n"
    "   ignoredThrough=Math.max(ignoredThrough,pending.id);clearPending();\n"
    "   if(wasControl)stopLocal(true);\n"
    "  }\n"
    " }\n"
    " updateButtons();\n"
    "}\n"
    "function validResult(r){\n"
    " return r&&r.kind==='command_result'&&u32(r.boot_id)&&u32(r.session_id)&&r.session_id>0&&\n"
    " u32(r.request_id)&&r.request_id>0&&u32(r.seq)&&u32(r.control_id)&&cmds.includes(r.cmd)&&ownKey(resultLabels,r.status)&&\n"
    " (!['ARM','CMD'].includes(r.cmd)||r.control_id>0);\n"
    "}\n"
    "function handleResult(r){\n"
    " if(boot===null||r.boot_id!==boot||r.request_id<=ignoredThrough||(session!==null&&r.session_id!==session))return;\n"
    " if(pending&&(r.request_id!==pending.id||r.cmd!==pending.cmd||\n"
    " (pending.session!==null&&r.session_id!==pending.session)||\n"
    " (r.cmd==='CMD'&&r.control_id!==pending.controlId)))return;\n"
    " const completed=pending,expected=pending!==null;\n"
    " clearPending();ignoredThrough=r.request_id;nextId=Math.max(nextId,r.request_id+1);\n"
    " notice.textContent='ESP 명령 처리 결과 수신';\n"
    " result.textContent='마지막 명령 결과 · '+r.cmd+' 요청 '+r.request_id+': '+resultLabels[r.status]+' ('+r.status+')';\n"
    " if(['ARM','CMD'].includes(r.cmd)){\n"
    "  if(r.status!=='OK')stopLocal(true);\n"
    "  else if(r.cmd==='ARM'&&intent&&expected){controlId=r.control_id;distanceArmSeq=r.seq;distanceStill=null;}\n"
    "  else if(r.cmd==='CMD'&&completed&&completed.distance_mm>0&&distanceTrial!==null&&distanceTrial.phase==='RUNNING'){\n"
    "   distanceTrial.accepted_seqs.push(r.seq);distanceObserve(latestTel);\n"
    "  }\n"
    "  else if(r.cmd==='CMD'&&completed&&completed.releaseZero){releaseZero=false;if(slowRun){slowRun.zeroAck={ms:performance.now(),seq:r.seq,id:r.request_id};slowAbort('zero_ack');}}\n"
    " }\n"
    " updateButtons();\n"
    "}\n"
    "function validStatus(s){\n"
    " const u32=v=>Number.isInteger(v)&&v>=0&&v<=4294967295;\n"
    " const i32=v=>Number.isInteger(v)&&v>=-2147483648&&v<=2147483647;\n"
    " const ms=v=>Number.isSafeInteger(v)&&v>=0;\n"
    " const i64text=v=>{\n"
    "  if(typeof v!=='string'||! /^-?(0|[1-9][0-9]{0,18})$/.test(v)||v==='-0')return false;\n"
    "  const negative=v[0]==='-', digits=negative?v.slice(1):v;\n"
    "  const limit=negative?'9223372036854775808':'9223372036854775807';\n"
    "  return digits.length<limit.length||(digits.length===limit.length&&digits<=limit);\n"
    " };\n"
    " if(!s||typeof s!=='object'||Array.isArray(s)||\n"
    "  !['ESP_ONLY','STM_UART'].includes(s.source)||!['AP','STA'].includes(s.mode)||\n"
    "  !['SETTLE','SYNC_WAIT','WAIT_DISARM_ACK','WAIT_PONG','READY','FAILED','MONITOR'].includes(s.startup_state)||\n"
    "  (s.startup_state==='MONITOR'&&s.source!=='ESP_ONLY')||\n"
    "  !u32(s.boot_id)||!ms(s.uptime_ms)||!u32(s.free_heap_bytes)||!u32(s.tel_count)||\n"
    "  !u32(s.stm_age_limit_ms)||s.stm_age_limit_ms===0||\n"
    "  typeof s.stm_connected!=='boolean'||typeof s.stm_stale!=='boolean'||\n"
    "  s.batt_mv!==null||s.battery_available!==false)return false;\n"
    " if(s.source==='ESP_ONLY'){\n"
    "  return !s.stm_connected&&!s.stm_stale&&s.stm_age_ms===null&&s.tel_count===0&&\n"
    "   ['stm_t_ms','state','reason','command_age_ms','last_seq','vx_mmps','w_mradps',\n"
    "    'left_pwm','right_pwm','left_cps','right_cps','drop','err',\n"
    "    'encoder_valid','encoder_t_ms','left_count','right_count',\n"
    "    'encoder_arm_valid','encoder_arm_seq'].every(k=>s[k]===null);\n"
    " }\n"
    " return ms(s.stm_age_ms)&&s.stm_connected===(s.stm_age_ms<=s.stm_age_limit_ms)&&\n"
    "  s.stm_stale===!s.stm_connected&&u32(s.stm_t_ms)&&\n"
    "  ['DISARMED','ARMED','FAULT'].includes(s.state)&&\n"
    "  typeof s.reason==='string'&&/^[A-Z0-9_]{1,31}$/.test(s.reason)&&\n"
    "  ['command_age_ms','last_seq','drop','err'].every(k=>u32(s[k]))&&\n"
    "  ['vx_mmps','w_mradps','left_pwm','right_pwm','left_cps','right_cps'].every(k=>i32(s[k]))&&\n"
    "  Math.abs(s.left_pwm)<=1000&&Math.abs(s.right_pwm)<=1000&&\n"
    "  typeof s.encoder_valid==='boolean'&&typeof s.encoder_arm_valid==='boolean'&&\n"
    "  u32(s.encoder_t_ms)&&u32(s.encoder_arm_seq)&&i64text(s.left_count)&&i64text(s.right_count);\n"
    "}\n"
    "function scheduleReconnect(){if(retry===null)retry=setTimeout(()=>{retry=null;connect();},1000);}\n"
    "function disconnect(ws,reason){\n"
    " if(socket!==ws||ws===null)return;\n"
    " socket=null;boot=null;session=null;startupFinished=false;\n"
    " clearTimeout(watchdog);watchdog=null;resetControl();\n"
    " const p=pending;clearPending();\n"
    " result.textContent=p?p.cmd+' 요청 '+p.id+': 결과 확인 불가 · '+reason:reason+' · 새 명령 결과 수신 대기';\n"
    " notice.textContent='연결 끊김 · 명령 송신 대기';control.textContent='제어 연결 끊김 · 수동 ARM 필요';\n"
    " link.textContent=reason+' · 아래 값은 마지막 수신 데이터';stm.textContent='STM 상태 확인 불가 · 마지막 수신 데이터';\n"
    " startup.textContent='부팅 응답 확인 불가';updateButtons();ws.close();scheduleReconnect();\n"
    "}\n"
    "function armWatchdog(ws){clearTimeout(watchdog);watchdog=setTimeout(()=>disconnect(ws,'상태 수신 시간 초과'),4000);}\n"
    "function connect(){\n"
    " if(socket!==null)return;\n"
    " clearPending();resetControl();boot=null;session=null;startupFinished=false;nextId=1;ignoredThrough=0;nextPingAt=0;\n"
    " notice.textContent='새 연결 · 명령 송신 대기';result.textContent='새 연결 · 명령 결과 수신 대기';\n"
    " const ws=new WebSocket('ws://'+location.host+'/ws');socket=ws;armWatchdog(ws);updateButtons();\n"
    " ws.onopen=()=>{\n"
    "  if(socket!==ws)return;\n"
    "  link.textContent='연결됨 · 새 상태 수신 대기';\n"
    "  try{ws.send('HELLO');}catch(error){disconnect(ws,'연결 등록 실패');return;}\n"
    "  armWatchdog(ws);updateButtons();\n"
    " };\n"
    " ws.onmessage=event=>{\n"
    "  if(socket!==ws)return;\n"
    "  try{\n"
    "   const r=JSON.parse(event.data);\n"
    "   if(r&&r.kind==='control_state'){if(!validControl(r))throw Error('control');handleControl(r);return;}\n"
    "   if(r&&r.kind==='command_notice'){if(!validNotice(r))throw Error('notice');handleNotice(r);return;}\n"
    "   if(r&&r.kind==='command_result'){if(!validResult(r))throw Error('result');handleResult(r);return;}\n"
    "   if(!validStatus(r))throw Error('status');\n"
    "   if(boot!==r.boot_id){\n"
    "    if(boot!==null){disconnect(ws,'ESP 부팅 변경');return;}\n"
    "    boot=r.boot_id;result.textContent='이번 ESP 부팅의 명령 결과 수신 대기';\n"
    "   }\n"
    "   startupFinished=['READY','FAILED'].includes(r.startup_state);\n"
    "   if(armWait!==null&&(r.startup_state!=='READY'||r.source!=='STM_UART'||!r.stm_connected||\n"
    "      r.state!=='DISARMED'||r.vx_mmps!==0||r.w_mradps!==0||r.left_pwm!==0||r.right_pwm!==0))\n"
    "    cancelArmWait('STM ARM 조건 변경 · 수동 ARM 필요');\n"
    "   latestTel=r;latestTelAt=performance.now();distanceObserve(r);\n"
    "   slowObserve(r);\n"
    "   data.textContent=JSON.stringify(r,null,2);link.textContent='WebSocket 수신 정상 · '+new Date().toLocaleTimeString();\n"
    "   startup.textContent='이번 ESP 부팅의 응답 확인: '+r.startup_state;\n"
    "   stm.textContent=r.source==='ESP_ONLY'?'STM TEL 아직 수신 없음':r.stm_stale?\n"
    "    'STM TEL 수신 중단 · '+r.stm_age_ms+' ms · 아래 STM 값은 마지막 정상 TEL':'STM TEL 수신 정상 · '+r.state+' / '+r.reason;\n"
    "   armWatchdog(ws);updateButtons();\n"
    "  }catch(error){disconnect(ws,'잘못된 상태 응답');}\n"
    " };\n"
    " ws.onerror=()=>disconnect(ws,'WebSocket 오류');ws.onclose=()=>disconnect(ws,'연결 끊김');\n"
    "}\n"
    "ping.onclick=()=>sendCommand('PING');disarm.onclick=()=>sendCommand('DISARM');arm.onclick=requestArm;\n"
    "for(const button of pointerButtons){\n"
    " button.onpointerdown=event=>beginMotion(event,button.id);\n"
    " button.onpointerup=endMotion;button.onpointercancel=cancelMotion;\n"
    " button.onlostpointercapture=cancelMotion;\n"
    " button.oncontextmenu=event=>event.preventDefault();\n"
    "}\n"
    "window.addEventListener('pointerup',endMotion);\n"
    "window.addEventListener('pointercancel',cancelMotion);\n"
    "window.addEventListener('pointermove',moveMotion);\n"
    "window.addEventListener('blur',()=>stopLocal(true));\n"
    "document.addEventListener('visibilitychange',()=>{if(document.hidden)stopLocal(true);});\n"
    "window.addEventListener('offline',()=>{if(socket!==null)disconnect(socket,'네트워크 연결 끊김');});\n"
    "window.addEventListener('online',()=>{clearTimeout(retry);retry=null;connect();});\n"
    "connect();\n"
    "dashboardTick();\n"
    "\n"
    "</script></body></html>\n";


#endif

static int status_json(char *json, size_t capacity)
{
    stm_telemetry_t tel;
    stm_gyro_t gyro;
    uint32_t tel_count;
    const char *startup_state;

    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    tel = s_stm_telemetry;
    gyro = s_stm_gyro;
    tel_count = s_stm_tel_count;
    startup_state = s_stm_startup_status;
    xSemaphoreGive(s_stm_lock);

    /* Snapshot을 복사한 뒤 시각을 읽어 rx_ms보다 앞서지 않게 한다. */
    const uint64_t uptime_ms = (uint64_t)esp_timer_get_time() / 1000U;
    const uint64_t age_ms = tel.valid ? uptime_ms - tel.rx_ms : 0U;
    const bool fresh = tel.valid && age_ms <= STM_TEL_STALE_MS;
    char gyro_json[144] = "null";
    if (fresh && gyro.valid && uptime_ms - gyro.received_ms <= STM_GYRO_STALE_MS) {
        const int n = snprintf(
            gyro_json, sizeof gyro_json,
            "{\"rx_ms\":%" PRIu32 ",\"seq\":%" PRIu32
            ",\"x_mrad_s\":%" PRIi32 ",\"y_mrad_s\":%" PRIi32
            ",\"z_mrad_s\":%" PRIi32 ",\"age_ms\":%" PRIu64 "}",
            gyro.rx_ms, gyro.seq, gyro.x, gyro.y, gyro.z,
            uptime_ms - gyro.received_ms);
        if (n <= 0 || (size_t)n >= sizeof gyro_json) {
            return -1;
        }
    }
    int length;

    if (!tel.valid) {
        length = snprintf(
            json, capacity,
            "{\"source\":\"ESP_ONLY\",\"mode\":\"%s\","
            "\"boot_id\":%" PRIu32 ",\"uptime_ms\":%" PRIu64 ","
            "\"free_heap_bytes\":%" PRIu32 ","
            "\"startup_state\":\"%s\","
            "\"stm_connected\":false,\"stm_stale\":false,"
            "\"stm_age_ms\":null,\"stm_age_limit_ms\":%u,"
            "\"tel_count\":0,\"stm_t_ms\":null,"
            "\"state\":null,\"reason\":null,"
            "\"command_age_ms\":null,\"last_seq\":null,"
            "\"vx_mmps\":null,\"w_mradps\":null,"
            "\"left_pwm\":null,\"right_pwm\":null,"
            "\"left_cps\":null,\"right_cps\":null,"
            "\"encoder_valid\":null,\"encoder_t_ms\":null,"
            "\"left_count\":null,\"right_count\":null,"
            "\"encoder_arm_valid\":null,\"encoder_arm_seq\":null,"
            "\"batt_mv\":null,\"battery_available\":false,"
            "\"drop\":null,\"err\":null,\"gyro\":null}",
            WIFI_LINK_MODE_NAME, s_boot_id, uptime_ms,
            esp_get_free_heap_size(), startup_state, STM_TEL_STALE_MS);
    } else {
        length = snprintf(
            json, capacity,
            "{\"source\":\"STM_UART\",\"mode\":\"%s\","
            "\"boot_id\":%" PRIu32 ",\"uptime_ms\":%" PRIu64 ","
            "\"free_heap_bytes\":%" PRIu32 ","
            "\"startup_state\":\"%s\","
            "\"stm_connected\":%s,\"stm_stale\":%s,"
            "\"stm_age_ms\":%" PRIu64 ",\"stm_age_limit_ms\":%u,"
            "\"tel_count\":%" PRIu32 ",\"stm_t_ms\":%" PRIu32 ","
            "\"state\":\"%s\",\"reason\":\"%s\","
            "\"command_age_ms\":%" PRIu32 ",\"last_seq\":%" PRIu32 ","
            "\"vx_mmps\":%" PRIi32 ",\"w_mradps\":%" PRIi32 ","
            "\"left_pwm\":%" PRIi32 ",\"right_pwm\":%" PRIi32 ","
            "\"left_cps\":%" PRIi32 ",\"right_cps\":%" PRIi32 ","
            "\"encoder_valid\":%s,\"encoder_t_ms\":%" PRIu32 ","
            "\"left_count\":\"%" PRId64 "\",\"right_count\":\"%" PRId64 "\","
            "\"encoder_arm_valid\":%s,\"encoder_arm_seq\":%" PRIu32 ","
            "\"batt_mv\":null,\"battery_available\":false,"
            "\"drop\":%" PRIu32 ",\"err\":%" PRIu32 ",\"gyro\":%s}",
            WIFI_LINK_MODE_NAME, s_boot_id, uptime_ms,
            esp_get_free_heap_size(), startup_state,
            fresh ? "true" : "false", fresh ? "false" : "true",
            age_ms, STM_TEL_STALE_MS, tel_count, tel.t_ms,
            tel.state, tel.reason, tel.command_age_ms, tel.last_seq,
            tel.vx_mmps, tel.w_mradps, tel.left_pwm, tel.right_pwm,
            tel.left_cps, tel.right_cps,
            tel.encoder_valid ? "true" : "false", tel.encoder_t_ms,
            tel.left_count, tel.right_count,
            tel.encoder_arm_valid ? "true" : "false", tel.encoder_arm_seq,
            tel.drop, tel.err, gyro_json);
    }

    if (length < 0 || (size_t)length >= capacity) {
        return -1;
    }
    return length;
}

static esp_err_t page_get(httpd_req_t *req)
{
    ESP_ERROR_CHECK(httpd_resp_set_type(req, "text/html; charset=utf-8"));
    ESP_ERROR_CHECK(httpd_resp_set_hdr(req, "Cache-Control", "no-store"));
    return httpd_resp_send(req, PAGE, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t status_get(httpd_req_t *req)
{
    char json[STATUS_JSON_SIZE];
    const int length = status_json(json, sizeof(json));
    if (length < 0) {
        return httpd_resp_send_err(
            req, HTTPD_500_INTERNAL_SERVER_ERROR, "Status buffer error");
    }

    ESP_ERROR_CHECK(httpd_resp_set_type(req, "application/json"));
    ESP_ERROR_CHECK(httpd_resp_set_hdr(req, "Cache-Control", "no-store"));
    return httpd_resp_send(req, json, length);
}

/* HTTP and UART serialize executor/ticket/session access with s_stm_lock.
 * Never hold this lock across UART/network I/O. Only UART task writes UART1. */
typedef struct {
    uint32_t id;
    uint32_t last_request_id;
    uint64_t last_accepted_ms;
    uint64_t last_cmd_ms;
    bool have_cmd;
    wifi_control_ticket_t ticket;
} wifi_ws_session_t;

static uint32_t s_wifi_ws_next_session_id;
static uint32_t s_wifi_command_owner_session_id;
static wifi_ws_session_t *s_sessions[WS_MAX_CLIENTS];
static wifi_control_executor_t s_control;
static wifi_control_ticket_pool_t s_ticket_pool;
static bool s_manual_stop_pending;
static wifi_command_request_t s_manual_stop_request;
static uint32_t s_manual_stop_seq;

static uint64_t wifi_control_now(void)
{
    return (uint64_t)esp_timer_get_time() / 1000U;
}

static const char *wifi_command_name(wifi_command_type_t type)
{
    switch (type) {
    case WIFI_COMMAND_PING: return "PING";
    case WIFI_COMMAND_DISARM: return "DISARM";
    case WIFI_COMMAND_ARM: return "ARM";
    case WIFI_COMMAND_CMD: return "CMD";
    default: return "UNKNOWN";
    }
}

static bool wifi_control_ready_locked(void)
{
    return strcmp(s_stm_startup_status, "READY") == 0;
}

static void wifi_control_cleanup_locked(void)
{
    if (!wifi_control_executor_needs_invalidation(&s_control)) return;
    for (size_t i = 0U; i < WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] != NULL) wifi_control_ticket_invalidate(&s_sessions[i]->ticket);
    }
    (void)xQueueReset(s_wifi_command_queue);
    s_wifi_command_owner_session_id = 0U;
    wifi_control_executor_inputs_cleared(&s_control);
}

#if TMR_ESP_DUTY_BENCH_ENABLED
/* 시험 요청과 허가는 s_stm_lock 안에서만 변경한다. */
typedef enum {
    DP_IDLE, DP_SELECT, DP_ARM, DP_ZERO, DP_START, DP_KEEP1, DP_KEEP2,
    DP_RESULT, DP_STOP, DP_STOP_TEL, DP_PASS, DP_ABORTED, DP_UNCONFIRMED
} dp_phase_t;

typedef enum { DP_UP, DP_DOWN, DP_RESTART, DP_RESTART_DOWN, DP_SEEK, DP_SEEK_STEP } dp_mode_t;
typedef enum { DP_BOTH = 0, DP_LEFT, DP_RIGHT } dp_target_t;
typedef struct {
    dp_mode_t mode;
    dp_target_t target;
    int direction;
    uint16_t low, high, step; /* 1 = 0.1 percentage point */
    int speed_cps;
    char ctl;
    unsigned pair91;
} dp_plan_t;

static struct {
    uint32_t session, boot, selection;
    uint32_t invalid_through, closed[WS_MAX_CLIENTS];
    uint64_t queued_at, refreshed_at;
    dp_plan_t plan;
    bool used, pending, live, stop_requested, finished, retired;
    const char *loss;
} preview_owner;

static void preview_revoke_locked(const char *reason)
{
    if (!preview_owner.live) return;
    preview_owner.live = false;
    preview_owner.pending = false;
    preview_owner.loss = reason;
}

/* A failed response can call closed(id) before the server frees the slot. */
static void preview_closed_locked(uint32_t id)
{
    for (size_t i=0; i<WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] && s_sessions[i]->id == id) preview_owner.closed[i] = id;
    }
    if (id && id==preview_owner.session) {
        preview_revoke_locked("owner_closed");
    }
}

static void preview_transport_lost_locked(void)
{
    preview_owner.invalid_through = s_wifi_ws_next_session_id;
    preview_revoke_locked("transport_lost");
}

static bool preview_session_locked(const wifi_ws_session_t *s, uint32_t boot,
                                   uint32_t session, uint32_t request)
{
    if (!s || !session || boot != s_boot_id || session <= preview_owner.invalid_through ||
        !wifi_control_ready_locked()) return false;
    for (size_t i=0; i<WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] == s && preview_owner.closed[i] != session &&
            s->id == session && request > s->last_request_id) return true;
    }
    return false;
}

/* HELLO는 등록만 담당한다. UART 태스크가 계획과 정지 표본을 다시 확인한다. */
static bool preview_select_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                  uint32_t request, dp_plan_t plan)
{
    if (preview_owner.used || !preview_session_locked(s, boot, session, request)) return false;
    const uint64_t now = wifi_control_now();
    preview_owner.used = preview_owner.live = preview_owner.pending = true;
    preview_owner.plan = plan;
    preview_owner.boot = boot;
    preview_owner.session = session;
    preview_owner.selection = s->last_request_id = request;
    preview_owner.queued_at = preview_owner.refreshed_at = s->last_accepted_ms = now;
    return true;
}

static bool preview_permitted_locked(uint64_t now)
{
    if (!preview_owner.live) return false;
    if (!wifi_control_ready_locked() || s_boot_id != preview_owner.boot)
        preview_revoke_locked("not_ready");
    else if (now < preview_owner.refreshed_at ||
             now - preview_owner.refreshed_at >= WIFI_CONTROL_SOURCE_MS)
        preview_revoke_locked("hold_timeout");
    else if (preview_owner.pending && now - preview_owner.queued_at >= WIFI_CONTROL_QUEUE_MS)
        preview_revoke_locked("queue_timeout");
    return preview_owner.live;
}

static bool preview_hold_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                uint32_t selection, uint32_t request)
{
    const uint64_t now = wifi_control_now();
    if (!preview_permitted_locked(now) || session != preview_owner.session ||
        selection != preview_owner.selection ||
        !preview_session_locked(s, boot, session, request)) return false;
    s->last_request_id = request;
    preview_owner.refreshed_at = s->last_accepted_ms = now;
    return true;
}

static bool preview_release_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                   uint32_t selection, uint32_t request)
{
    if (!preview_owner.live || session != preview_owner.session ||
        selection != preview_owner.selection ||
        !preview_session_locked(s, boot, session, request)) return false;
    s->last_request_id = request;
    s->last_accepted_ms = wifi_control_now();
    preview_revoke_locked("released");
    return true;
}

/* Existing DISARM bypasses ownership. ACCEPTED only means queued locally. */
static const char *preview_command_locked(wifi_ws_session_t *s, wifi_command_request_t *r)
{
    if (r->type != WIFI_COMMAND_DISARM) return "PREVIEW_ONLY";
    if (preview_owner.finished) return "PREVIEW_CLOSED";
    r->ws_session_id = s->id;
    s->last_request_id = r->request_id;
    s->last_accepted_ms = r->accepted_ms = wifi_control_now();
    preview_owner.used = preview_owner.stop_requested = true;
    preview_revoke_locked("manual_stop");
    return NULL;
}

static int pv_snapshot(wifi_ws_session_t *, char *, size_t);
static esp_err_t pv_receive(httpd_req_t *, wifi_ws_session_t *, const uint8_t *, size_t);
#endif

static void wifi_control_closed(uint32_t id)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
#if TMR_ESP_DUTY_BENCH_ENABLED
    preview_closed_locked(id);
#endif
    wifi_control_executor_owner_closed(&s_control, id, wifi_control_now());
    if (s_wifi_command_owner_session_id == id) {
        s_wifi_command_owner_session_id = 0U;
        (void)xQueueReset(s_wifi_command_queue);
    }
    wifi_control_cleanup_locked();
    xSemaphoreGive(s_stm_lock);
}

static void wifi_control_transport_lost(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
#if TMR_ESP_DUTY_BENCH_ENABLED
    preview_transport_lost_locked();
#endif
    wifi_uart_test_cancel_locked();
    /* An unrelated read-only tab must not stop a different owner. This helper
     * is for loss of the whole transport; per-session loss uses closed(id). */
    if (s_control.state.owner.ws_session_id != 0U) {
        wifi_control_executor_stop(&s_control, WIFI_CONTROL_REASON_OWNER_CLOSED, wifi_control_now());
    }
    s_wifi_command_owner_session_id = 0U;
    (void)xQueueReset(s_wifi_command_queue);
    wifi_control_cleanup_locked();
    xSemaphoreGive(s_stm_lock);
}

static void wifi_ws_session_free(void *context)
{
    wifi_ws_session_t *session = context;
    if (session == NULL) return;
    wifi_control_closed(session->id);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    wifi_control_ticket_invalidate(&session->ticket);
    for (size_t i = 0U; i < WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i] == session) {
#if TMR_ESP_DUTY_BENCH_ENABLED
            if (preview_owner.session==session->id) preview_owner.retired=true;
#endif
            s_sessions[i] = NULL;
        }
    }
    xSemaphoreGive(s_stm_lock);
    free(session);
}

static wifi_ws_session_t *wifi_ws_session_get(httpd_req_t *req)
{
    if (req->sess_ctx != NULL) return req->sess_ctx;
    wifi_ws_session_t *session = calloc(1U, sizeof(*session));
    if (session == NULL) return NULL;
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    size_t slot = 0U;
    while (slot < WS_MAX_CLIENTS && s_sessions[slot] != NULL) ++slot;
    if (slot == WS_MAX_CLIENTS || s_wifi_ws_next_session_id == UINT32_MAX) {
        xSemaphoreGive(s_stm_lock);
        free(session);
        return NULL;
    }
    session->id = ++s_wifi_ws_next_session_id;
    s_sessions[slot] = session;
    xSemaphoreGive(s_stm_lock);
    req->sess_ctx = session;
    req->free_ctx = wifi_ws_session_free;
    return session;
}

/* Called with s_stm_lock held. A NULL result means accepted, not STM success. */
static const char *wifi_command_admit_locked(
    wifi_ws_session_t *session, wifi_command_request_t *request)
{
    const uint64_t now = wifi_control_now();
    wifi_control_executor_poll(&s_control, wifi_control_ready_locked(), now);
    wifi_control_cleanup_locked();
    if (request->expected_boot_id != s_boot_id) return "BOOT_MISMATCH";
    if (request->request_id <= session->last_request_id) return "DUPLICATE";
    if (!wifi_control_ready_locked() && strcmp(s_stm_startup_status, "FAILED") != 0)
        return "STARTUP_PENDING";
#if TMR_ESP_DUTY_BENCH_ENABLED
    return preview_command_locked(session, request);
#endif
    if (WIFI_UART_PARTIAL_TEST_MODE != 0U && request->type != WIFI_COMMAND_DISARM)
        return "BUSY"; /* Bench image: normal control stays disabled. */
    request->ws_session_id = session->id;
    request->accepted_ms = now;
    if (request->type == WIFI_COMMAND_DISARM) {
        /* Stop bypasses normal command rate/busy gates. One stop result slot. */
        if (s_manual_stop_pending) return "BUSY";
        wifi_uart_test_cancel_locked();
        s_manual_stop_request = *request;
        s_manual_stop_seq = 0U;
        s_manual_stop_pending = true;
        if (s_control.state.phase != WIFI_CONTROL_STOPPING) {
            wifi_control_executor_stop(&s_control, WIFI_CONTROL_REASON_MANUAL_STOP, now);
        } else if (s_control.state.pending == WIFI_CONTROL_OP_DISARM) {
            s_manual_stop_seq = s_control.state.pending_seq;
        } else if (s_control.state.stop_ack) {
            s_manual_stop_seq = s_control.state.confirm_seq;
        }
        wifi_control_cleanup_locked();
    } else if (request->type == WIFI_COMMAND_PING) {
        if (session->last_request_id != 0U && now - session->last_accepted_ms < WIFI_COMMAND_MIN_INTERVAL_MS)
            return "RATE_LIMIT";
        if (s_manual_stop_pending || s_wifi_command_owner_session_id != 0U ||
            !wifi_control_executor_allows_ping(&s_control)) return "BUSY";
        if (xQueueSend(s_wifi_command_queue, request, 0) != pdPASS) return "QUEUE_FULL";
        s_wifi_command_owner_session_id = session->id;
    } else if (request->type == WIFI_COMMAND_ARM || request->type == WIFI_COMMAND_CMD) {
        if (request->type == WIFI_COMMAND_CMD && session->have_cmd && now - session->last_cmd_ms < 50U)
            return "RATE_LIMIT";
        if (s_manual_stop_pending || s_wifi_command_owner_session_id != 0U) return "BUSY";
        request->control.ws_session_id = session->id;
        const wifi_control_submit_status_t status = wifi_control_executor_submit(
            &s_control, &request->control, &session->ticket,
            wifi_control_ready_locked(), true, now);
        wifi_control_cleanup_locked();
        switch (status) {
        case WIFI_EXEC_ACCEPTED: break;
        case WIFI_EXEC_BOOT_MISMATCH: return "BOOT_MISMATCH";
        case WIFI_EXEC_TICKET_REJECTED: return "TICKET_REJECTED";
        case WIFI_EXEC_NOT_READY: return "NOT_READY";
        case WIFI_EXEC_BUSY: case WIFI_EXEC_OUTPUT_PENDING: return "BUSY";
        default: return "BAD_INPUT";
        }
        if (request->type == WIFI_COMMAND_CMD) {
            session->have_cmd = true;
            session->last_cmd_ms = now;
        }
    } else return "BAD_INPUT";
    session->last_request_id = request->request_id;
    session->last_accepted_ms = now;
    return NULL;
}

static int wifi_control_snapshot(wifi_ws_session_t *session, char *json, size_t capacity)
{
#if TMR_ESP_DUTY_BENCH_ENABLED
    return pv_snapshot(session, json, capacity);
#endif
    static const char *const phases[] = {"IDLE", "ARM_PENDING", "ZERO_PENDING", "ACTIVE", "STOPPING", "BLOCKED"};
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const uint64_t now = wifi_control_now();
    wifi_control_executor_poll(&s_control, wifi_control_ready_locked(), now);
    wifi_control_cleanup_locked();
    const wifi_control_state_t *state = &s_control.state;
    const bool available = WIFI_UART_PARTIAL_TEST_MODE == 0U && !s_manual_stop_pending && s_wifi_command_owner_session_id == 0U &&
        !s_control.queued && !s_control.waiting && !s_control.prepared && !s_control.have_result;
    const bool fresh = state->have_tel && now >= state->tel_received_ms &&
        now - state->tel_received_ms < WIFI_CONTROL_TEL_MS;
    const bool zero = fresh && state->tel.vx_mmps == 0 && state->tel.w_mradps == 0 &&
        state->tel.left_pwm == 0 && state->tel.right_pwm == 0;
    const bool arm = available && wifi_control_ready_locked() && state->phase == WIFI_CONTROL_IDLE &&
        zero && state->tel.state == WIFI_CONTROL_STM_DISARMED;
    const bool cmd = available && (state->phase == WIFI_CONTROL_ZERO_PENDING || state->phase == WIFI_CONTROL_ACTIVE) &&
        state->owner.ws_session_id == session->id;
    if (!arm && !cmd) {
        wifi_control_ticket_invalidate(&session->ticket);
    } else {
        const wifi_control_type_t purpose = arm ? WIFI_CONTROL_ARM : WIFI_CONTROL_CMD;
        const uint32_t control_id = arm ? 0U : state->owner.control_id;
        if (session->ticket.purpose != purpose || session->ticket.control_id != control_id)
            wifi_control_ticket_invalidate(&session->ticket);
        (void)wifi_control_ticket_issue(&s_ticket_pool, &session->ticket, session->id, purpose, control_id, now);
    }
    const bool valid = session->ticket.valid && now < session->ticket.expires_ms;
    const uint32_t ttl = valid ? (uint32_t)(session->ticket.expires_ms - now) : 0U;
    const int length = snprintf(json, capacity,
        "{\"kind\":\"control_state\",\"boot_id\":%" PRIu32 ",\"session_id\":%" PRIu32
        ",\"phase\":\"%s\",\"owner_session\":%" PRIu32 ",\"control_id\":%" PRIu32
        ",\"ticket\":%" PRIu32 ",\"purpose\":\"%s\",\"ttl_ms\":%" PRIu32
        ",\"zero_only\":%s,\"control_reason\":%u}",
        s_boot_id, session->id, phases[state->phase],
        state->owner.ws_session_id, state->owner.control_id,
        valid ? session->ticket.id : 0U,
        valid ? (arm ? "ARM" : "CMD") : "NONE", ttl,
        WIFI_CONTROL_ZERO_ONLY ? "true" : "false",
        (unsigned)state->reason);
    xSemaphoreGive(s_stm_lock);
    return length >= 0 && (size_t)length < capacity ? length : -1;
}

/* HTTP 핸들러에서 접수/거부만 즉시 알린다. STM 응답을 기다리지 않는다. */
static esp_err_t wifi_ws_send_notice(
    httpd_req_t *req, const wifi_command_request_t *request,
    const char *stage, const char *reason)
{
    char request_id[16] = "null";
    char command[12] = "null";

    if (request != NULL) {
        (void)snprintf(request_id, sizeof(request_id), "%" PRIu32, request->request_id);
        (void)snprintf(
            command, sizeof(command), "\"%s\"",
            wifi_command_name(request->type));
    }

    const wifi_ws_session_t *session = req->sess_ctx;
    const uint32_t session_id = session == NULL ? 0U : session->id;
    char json[256];
    const int length = snprintf(
        json, sizeof(json),
        "{\"kind\":\"command_notice\",\"boot_id\":%" PRIu32
        ",\"session_id\":%" PRIu32 ",\"request_id\":%s,\"cmd\":%s"
        ",\"stage\":\"%s\",\"reason\":\"%s\"}",
        s_boot_id, session_id, request_id, command, stage, reason);

    if (length < 0 || (size_t)length >= sizeof(json)) {
        ESP_LOGE(TAG, "W5 notice JSON buffer error");
        return ESP_FAIL;
    }

    httpd_ws_frame_t frame = {
        .type = HTTPD_WS_TYPE_TEXT,
        .payload = (uint8_t *)json,
        .len = (size_t)length
    };
    const esp_err_t result = httpd_ws_send_frame(req, &frame);

    if (result != ESP_OK) {
        ESP_LOGW(TAG, "W5 notice send failed; closing connection");
    }
    return result;
}

static esp_err_t ws_receive(httpd_req_t *req)
{
    httpd_ws_frame_t frame = {0};
    esp_err_t result = httpd_ws_recv_frame(req, &frame, 0);
    if (result != ESP_OK) return result;
    const bool pong = frame.type == HTTPD_WS_TYPE_PONG;
    if (!frame.final || (frame.type != HTTPD_WS_TYPE_TEXT && !pong) ||
        frame.len > WIFI_COMMAND_MAX_FRAME_SIZE || (pong && frame.len > 125U)) return ESP_FAIL;
    uint8_t payload[WIFI_COMMAND_MAX_FRAME_SIZE];
    frame.payload = payload;
    if (frame.len > 0U) {
        result = httpd_ws_recv_frame(req, &frame, sizeof(payload));
        if (result != ESP_OK) return result;
    }
    if (pong) return ESP_OK;
    wifi_ws_session_t *session = wifi_ws_session_get(req);
    if (session == NULL) return ESP_FAIL;
    /* HELLO only registers the live connection. It never queues a UART command. */
    if (frame.len == 5U && memcmp(payload, "HELLO", 5U) == 0) return ESP_OK;
#if TMR_ESP_DUTY_BENCH_ENABLED
    if (frame.len >= 3U && memcmp(payload, "BV,", 3U) == 0)
        return pv_receive(req, session, payload, frame.len);
#endif
    wifi_command_request_t request = {0};
    if (!wifi_command_parse((const char *)payload, frame.len, &request)) {
        if (wifi_control_parse((const char *)payload, frame.len, &request.control) != WIFI_CONTROL_PARSE_OK) {
            wifi_control_closed(session->id);
            return wifi_ws_send_notice(req, NULL, "REJECTED", "BAD_FORMAT");
        }
        request.type = request.control.type == WIFI_CONTROL_ARM ? WIFI_COMMAND_ARM : WIFI_COMMAND_CMD;
        request.request_id = request.control.request_id;
        request.expected_boot_id = request.control.expected_boot_id;
    }
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const wifi_control_ticket_t ticket_before = session->ticket;
    const uint64_t check_begin_ms = wifi_control_now();
    const char *rejection = wifi_command_admit_locked(session, &request);
    const uint64_t check_end_ms = wifi_control_now();
    const bool ticket_valid_after = session->ticket.valid;
    xSemaphoreGive(s_stm_lock);
    if (rejection != NULL) {
        ESP_LOGW(TAG, "WS rejected: %s request=%" PRIu32, rejection, request.request_id);
        if (strcmp(rejection, "TICKET_REJECTED") == 0) {
            /* Capture under the lock; print only after releasing it. */
            ESP_LOGW(TAG,
                "TICKET DEBUG: cmd=%s request=%" PRIu32
                " got=%" PRIu32 " expected=%" PRIu32 " valid=%u/%u"
                " check_ms=%" PRIu64 "..%" PRIu64
                " issued_ms=%" PRIu64 " expires_ms=%" PRIu64
                " boot=%" PRIu32 "/%" PRIu32
                " session=%" PRIu32 "/%" PRIu32
                " control=%" PRIu32 "/%" PRIu32 " purpose=%u/%u",
                wifi_command_name(request.type), request.request_id,
                request.control.ticket, ticket_before.id,
                (unsigned)ticket_before.valid, (unsigned)ticket_valid_after,
                check_begin_ms, check_end_ms,
                ticket_before.issued_ms, ticket_before.expires_ms,
                request.control.expected_boot_id, ticket_before.boot_id,
                request.control.ws_session_id, ticket_before.ws_session_id,
                request.control.control_id, ticket_before.control_id,
                (unsigned)request.control.type, (unsigned)ticket_before.purpose);
        }
    } else {
        ESP_LOGI(TAG, "WS QUEUED: %s request=%" PRIu32 " session=%" PRIu32,
            wifi_command_name(request.type), request.request_id, request.ws_session_id);
    }
    result = wifi_ws_send_notice(req, &request, rejection == NULL ? "ACCEPTED" : "REJECTED",
        rejection == NULL ? "QUEUED" : rejection);
    if (result != ESP_OK) wifi_control_closed(session->id);
    return result;
}

/* HTTP 태스크에서만 실행: 결과를 요청했던 연결 하나에 전달한다. */
static void ws_command_results(httpd_handle_t server)
{
    wifi_command_result_t result;
    for (size_t n = 0U; n < WIFI_COMMAND_RESULT_QUEUE_LENGTH; ++n) {
        if (xQueueReceive(s_wifi_command_result_queue, &result, 0) != pdPASS) break;
        if (result.request.expected_boot_id != s_boot_id) continue;
        int clients[WS_MAX_CLIENTS];
        size_t count = WS_MAX_CLIENTS;
        if (httpd_get_client_list(server, &count, clients) != ESP_OK) {
            wifi_control_transport_lost();
            return;
        }
        char json[320];
        const int length = snprintf(json, sizeof(json),
            "{\"kind\":\"command_result\",\"boot_id\":%" PRIu32 ",\"session_id\":%" PRIu32
            ",\"request_id\":%" PRIu32 ",\"cmd\":\"%s\",\"seq\":%" PRIu32
            ",\"control_id\":%" PRIu32 ",\"status\":\"%s\"}",
            s_boot_id, result.request.ws_session_id, result.request.request_id,
            wifi_command_name(result.request.type), result.seq, result.control_id, result.status);
        if (length < 0 || (size_t)length >= sizeof(json)) {
            wifi_control_closed(result.request.ws_session_id);
            continue;
        }
        for (size_t i = 0U; i < count; ++i) {
            if (httpd_ws_get_fd_info(server, clients[i]) != HTTPD_WS_CLIENT_WEBSOCKET) continue;
            const wifi_ws_session_t *session = httpd_sess_get_ctx(server, clients[i]);
            if (session == NULL || session->id != result.request.ws_session_id) continue;
            httpd_ws_frame_t frame = {.type = HTTPD_WS_TYPE_TEXT, .payload = (uint8_t *)json, .len = (size_t)length};
            if (httpd_ws_send_frame_async(server, clients[i], &frame) != ESP_OK) {
                wifi_control_closed(session->id);
                (void)httpd_sess_trigger_close(server, clients[i]);
            }
            break;
        }
    }
}

static void ws_broadcast(void *arg)
{
    const httpd_handle_t server = (httpd_handle_t)arg;
    static uint64_t last_status_ms;
    ws_command_results(server);
    const uint64_t now = wifi_control_now();
    const bool send_status = now - last_status_ms >= WS_PERIOD_MS;
    char status[STATUS_JSON_SIZE];
    const int status_length = send_status ? status_json(status, sizeof(status)) : -1;
    if (send_status) last_status_ms = now;
    int clients[WS_MAX_CLIENTS];
    size_t count = WS_MAX_CLIENTS;
    if (httpd_get_client_list(server, &count, clients) != ESP_OK) {
        wifi_control_transport_lost();
    } else for (size_t i = 0U; i < count; ++i) {
        if (httpd_ws_get_fd_info(server, clients[i]) != HTTPD_WS_CLIENT_WEBSOCKET) continue;
        wifi_ws_session_t *session = httpd_sess_get_ctx(server, clients[i]);
        esp_err_t result = ESP_OK;
        if (status_length >= 0) {
            httpd_ws_frame_t frame = {.type = HTTPD_WS_TYPE_TEXT, .payload = (uint8_t *)status, .len = (size_t)status_length};
            result = httpd_ws_send_frame_async(server, clients[i], &frame);
        }
        if (result == ESP_OK && session != NULL) {
#if TMR_ESP_DUTY_BENCH_ENABLED
            if (!send_status) continue;
#endif
            char control[512];
            const int length = wifi_control_snapshot(session, control, sizeof(control));
            if (length < 0) result = ESP_FAIL;
            else {
                httpd_ws_frame_t frame = {.type = HTTPD_WS_TYPE_TEXT, .payload = (uint8_t *)control, .len = (size_t)length};
                result = httpd_ws_send_frame_async(server, clients[i], &frame);
            }
        }
        if (result != ESP_OK) {
            if (session != NULL) wifi_control_closed(session->id);
            (void)httpd_sess_trigger_close(server, clients[i]);
        }
    }
    atomic_store(&s_ws_work_pending, false);
}

static void ws_schedule(void)
{
    xSemaphoreTake(s_server_lock, portMAX_DELAY);
    if (s_server != NULL && !atomic_load(&s_ws_work_pending)) {
        atomic_store(&s_ws_work_pending, true);
        if (httpd_queue_work(s_server, ws_broadcast, s_server) != ESP_OK) {
            atomic_store(&s_ws_work_pending, false);
            ESP_LOGW(TAG, "WS work queue failed");
        }
    }
    xSemaphoreGive(s_server_lock);
}

static void server_stop(void)
{
    wifi_control_transport_lost();
    xSemaphoreTake(s_server_lock, portMAX_DELAY);
    const httpd_handle_t server = s_server;
    s_server = NULL;
    xSemaphoreGive(s_server_lock);

    if (server != NULL) {
        ESP_ERROR_CHECK(httpd_stop(server));
        ESP_LOGI(TAG, "HTTP/WS server stopped");
    }
}

#if TMR_ESP_DUTY_BENCH_ENABLED
static esp_err_t room114_get(httpd_req_t *req);
#endif

static void server_start(uint16_t max_clients)
{
    xSemaphoreTake(s_server_lock, portMAX_DELAY);
    if (s_server != NULL) {
        xSemaphoreGive(s_server_lock);
        return;
    }

    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.stack_size = 6144;
    config.max_open_sockets = max_clients;
    config.lru_purge_enable = true;
    config.recv_wait_timeout = 2;
    config.send_wait_timeout = 2;
    ESP_ERROR_CHECK(httpd_start(&s_server, &config));

    const httpd_uri_t page_uri = {
        .uri = "/",
        .method = HTTP_GET,
        .handler = page_get
    };

    const httpd_uri_t status_uri = {
        .uri = "/api/status",
        .method = HTTP_GET,
        .handler = status_get
    };

    const httpd_uri_t ws_uri = {
        .uri = "/ws",
        .method = HTTP_GET,
        .handler = ws_receive,
        .is_websocket = true,
        .handle_ws_control_frames = false
    };

    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &page_uri));
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &status_uri));
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &ws_uri));

#if TMR_ESP_DUTY_BENCH_ENABLED
    const httpd_uri_t room_uri = {
        .uri = "/api/room02.csv", .method = HTTP_GET, .handler = room114_get
    };
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &room_uri));
#endif
    if (WIFI_UART_PARTIAL_TEST_MODE != 0U) {
        const httpd_uri_t test_uri = {
            .uri = "/api/uart-partial-test", .method = HTTP_POST,
            .handler = wifi_uart_test_post
        };
        ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &test_uri));
        ESP_LOGW(TAG, "UART TEST IMAGE mode=%u: normal PING/ARM/CMD disabled",
                 (unsigned)WIFI_UART_PARTIAL_TEST_MODE);
    }
    atomic_store(&s_ws_work_pending, false);
    xSemaphoreGive(s_server_lock);

    esp_netif_ip_info_t info;
    ESP_ERROR_CHECK(esp_netif_get_ip_info(s_netif, &info));
    ESP_LOGI(TAG, "Open http://" IPSTR "/", IP2STR(&info.ip));
    ESP_LOGI(TAG, "WebSocket status: /ws, period=%u ms", WS_PERIOD_MS);
}

#define STM_UART_PORT UART_NUM_1
#define STM_UART_TX_PIN 17
#define STM_UART_RX_PIN 18
#define STM_UART_RX_BUFFER_SIZE 1024
#define STM_UART_LINE_SIZE 512U

/* 이 수신 상태는 stm_uart_rx_task만 사용한다. */
static char s_stm_rx_line[STM_UART_LINE_SIZE];
static size_t s_stm_rx_length;

/* 수신 시작 시 이미 전송 중인 첫 줄은 버린다. */
static bool s_stm_discard_until_lf = true;

static void stm_uart_init(void)
{
    const uart_config_t config = {
        .baud_rate = 115200,
        .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT
    };

    ESP_ERROR_CHECK(uart_driver_install(
        STM_UART_PORT, STM_UART_RX_BUFFER_SIZE,
        0, 0, NULL, 0));
    
    ESP_ERROR_CHECK(uart_param_config(STM_UART_PORT, &config));

    ESP_ERROR_CHECK(uart_set_pin(
        STM_UART_PORT,
        STM_UART_TX_PIN, STM_UART_RX_PIN,
        UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE));

    ESP_LOGI(TAG, "STM UART RX ready: TX=GPIO17 RX=GPIO18 115200/8N1");
}

static const char *stm_find_field_value(
    const char *line, const char *key)
{
    const size_t key_length = strlen(key);
    const char *field = line;
    const char *value = NULL;

    while (*field != '\0') {
        if (strncmp(field, key, key_length) == 0) {
            if (value != NULL) {
                return NULL;
            }
            value = field + key_length;
        }

        const char *comma = strchr(field, ',');
        if (comma == NULL) {
            break;
        }
        field = comma + 1;
    }

    return value;
}

static bool stm_parse_u32_field(
    const char *line, const char *key, uint32_t *out)
{
    const char *pos = stm_find_field_value(line, key);
    if (pos == NULL || *pos < '0' || *pos > '9') {
        return false;
    }

    uint32_t value = 0U;

    while (*pos >= '0' && *pos <= '9') {
        const uint32_t digit = (uint32_t)(*pos - '0');
        if (value > (UINT32_MAX - digit) / 10U) {
            return false;
        }
        value = value * 10U + digit;
        ++pos;
    }

    if (*pos != ',' && *pos != '\0') {
        return false;
    }

    *out = value;
    return true;
}

static bool stm_parse_i32_field(
    const char *line, const char *key, int32_t *out)
{
    const char *pos = stm_find_field_value(line, key);
    if (pos == NULL) {
        return false;
    }

    const bool negative = *pos == '-';
    if (negative) {
        ++pos;
    }
    if (*pos < '0' || *pos > '9') {
        return false;
    }

    const uint32_t limit =
        negative ? 2147483648U : 2147483647U;
    uint32_t magnitude = 0U;

    while (*pos >= '0' && *pos <= '9') {
        const uint32_t digit = (uint32_t)(*pos - '0');
        if (magnitude > (limit - digit) / 10U) {
            return false;
        }
        magnitude = magnitude * 10U + digit;
        ++pos;
    }

    if (*pos != ',' && *pos != '\0') {
        return false;
    }

    if (negative) {
        *out = magnitude == 2147483648U
            ? INT32_MIN : -(int32_t)magnitude;
    } else {
        *out = (int32_t)magnitude;
    }

    return true;
}

static bool stm_parse_i64_field(
    const char *line, const char *key, int64_t *out)
{
    const char *pos = stm_find_field_value(line, key);
    if (pos == NULL) {
        return false;
    }

    const bool negative = *pos == '-';
    if (negative) {
        ++pos;
    }
    if (*pos < '0' || *pos > '9') {
        return false;
    }

    const uint64_t limit = negative
        ? (uint64_t)INT64_MAX + 1U : (uint64_t)INT64_MAX;
    uint64_t magnitude = 0U;
    while (*pos >= '0' && *pos <= '9') {
        const uint64_t digit = (uint64_t)(*pos - '0');
        if (magnitude > (limit - digit) / 10U) {
            return false;
        }
        magnitude = magnitude * 10U + digit;
        ++pos;
    }
    if (*pos != ',' && *pos != '\0') {
        return false;
    }

    *out = negative
        ? (magnitude == (uint64_t)INT64_MAX + 1U
            ? INT64_MIN : -(int64_t)magnitude)
        : (int64_t)magnitude;
    return true;
}

static bool stm_parse_text_field(
    const char *line, const char *key,
    char *out, size_t capacity)
{
    const char *pos = stm_find_field_value(line, key);
    if (pos == NULL) {
        return false;
    }

    const size_t length = strcspn(pos, ",");
    if (length == 0U || length >= capacity) {
        return false;
    }

    for (size_t i = 0U; i < length; ++i) {
        const char c = pos[i];
        if (!((c >= 'A' && c <= 'Z') ||
              (c >= '0' && c <= '9') || c == '_')) {
            return false;
        }
    }

    memcpy(out, pos, length);
    out[length] = '\0';
    return true;
}

static bool stm_parse_tel(
    const char *line, stm_telemetry_t *out)
{
    if (line == NULL || out == NULL ||
        strncmp(line, "TEL,", 4) != 0) {
        return false;
    }

    const size_t length = strlen(line);
    if (line[length - 1U] == ',' ||
        strstr(line, ",,") != NULL) {
        return false;
    }

    /* 확장 TEL 계약은 20개 필드다. */
    size_t field_count = 0U;
    for (const char *pos = line; *pos != '\0'; ++pos) {
        if (*pos == ',') {
            ++field_count;
        }
    }
    if (field_count != 20U) {
        return false;
    }

    uint32_t encoder_valid;
    uint32_t encoder_arm_valid;
    const bool fields_ok =
        stm_parse_u32_field(line, "t_ms=", &out->t_ms) &&
        stm_parse_text_field(
            line, "state=", out->state, sizeof(out->state)) &&
        stm_parse_text_field(
            line, "reason=", out->reason, sizeof(out->reason)) &&
        stm_parse_u32_field(
            line, "command_age_ms=", &out->command_age_ms) &&
        stm_parse_u32_field(line, "last_seq=", &out->last_seq) &&
        stm_parse_i32_field(line, "vx_mmps=", &out->vx_mmps) &&
        stm_parse_i32_field(line, "w_mradps=", &out->w_mradps) &&
        stm_parse_i32_field(line, "left_pwm=", &out->left_pwm) &&
        stm_parse_i32_field(line, "right_pwm=", &out->right_pwm) &&
        stm_parse_i32_field(line, "left_cps=", &out->left_cps) &&
        stm_parse_i32_field(line, "right_cps=", &out->right_cps) &&
        stm_parse_u32_field(line, "encoder_valid=", &encoder_valid) &&
        stm_parse_u32_field(line, "encoder_t_ms=", &out->encoder_t_ms) &&
        stm_parse_i64_field(line, "left_count=", &out->left_count) &&
        stm_parse_i64_field(line, "right_count=", &out->right_count) &&
        stm_parse_u32_field(line, "encoder_arm_valid=", &encoder_arm_valid) &&
        stm_parse_u32_field(line, "encoder_arm_seq=", &out->encoder_arm_seq) &&
        stm_parse_u32_field(line, "batt_mv=", &out->batt_mv) &&
        stm_parse_u32_field(line, "drop=", &out->drop) &&
        stm_parse_u32_field(line, "err=", &out->err);

    if (!fields_ok || encoder_valid > 1U || encoder_arm_valid > 1U) {
        return false;
    }

    out->encoder_valid = encoder_valid != 0U;
    out->encoder_arm_valid = encoder_arm_valid != 0U;

    const bool state_ok =
        strcmp(out->state, "DISARMED") == 0 ||
        strcmp(out->state, "ARMED") == 0 ||
        strcmp(out->state, "FAULT") == 0;

    return state_ok &&
        out->left_pwm >= -1000 && out->left_pwm <= 1000 &&
        out->right_pwm >= -1000 && out->right_pwm <= 1000;
}

#define STM_STARTUP_SETTLE_MS 500U
#define STM_STARTUP_SYNC_WAIT_MS 100U
#define STM_STARTUP_RESPONSE_MS 500U
#define STM_STARTUP_MAX_ATTEMPTS 3U

typedef enum {
    STM_STARTUP_SETTLE,
    STM_STARTUP_SYNC_WAIT,
    STM_STARTUP_WAIT_DISARM_ACK,
    STM_STARTUP_WAIT_PONG,
    STM_STARTUP_READY,
    STM_STARTUP_FAILED
} stm_startup_state_t;

/* 아래 상태는 stm_uart_rx_task만 읽고 변경한다. */
typedef struct {
    stm_startup_state_t state;
    uint64_t phase_ms;
    uint32_t disarm_seq;
    uint32_t ping_seq;
    unsigned attempts;
    bool disarm_ack;
    bool pong;
} stm_startup_t;

static stm_startup_t s_stm_startup;

static void stm_startup_fail(const char *reason)
{
    if (s_stm_startup.state == STM_STARTUP_FAILED) {
        return;
    }

    s_stm_startup.state = STM_STARTUP_FAILED;
    ESP_LOGE(TAG, "STARTUP FAILED: %s", reason);
}

static void stm_startup_begin(void)
{
    const uint32_t seq = esp_random();

    s_stm_startup = (stm_startup_t) {
        .state = STM_STARTUP_SETTLE,
        .phase_ms = (uint64_t)esp_timer_get_time() / 1000U,
        .disarm_seq = seq,
        .ping_seq = seq + 1U
    };

    ESP_LOGI(
        TAG,
        "STARTUP: settle; DISARM seq=%" PRIu32
        " PING seq=%" PRIu32,
        s_stm_startup.disarm_seq,
        s_stm_startup.ping_seq);
}

static void stm_startup_send_request(bool ping, uint64_t now_ms)
{
    const char *command = ping ? "PING" : "DISARM";
    const uint32_t seq = ping
        ? s_stm_startup.ping_seq
        : s_stm_startup.disarm_seq;

    char frame[48];
    const int length = snprintf(
        frame, sizeof(frame),
        "%s%s,seq=%" PRIu32 "\n",
        ping ? "" : WIFI_CONTROL_UART_CANCEL, command, seq);

    if (length <= 0 || (size_t)length >= sizeof(frame)) {
        stm_startup_fail("request formatting failed");
        return;
    }

    if (uart_write_bytes(
            STM_UART_PORT, frame, (size_t)length) != length) {
        stm_startup_fail("request TX failed");
        return;
    }

    s_stm_startup.state = ping
        ? STM_STARTUP_WAIT_PONG
        : STM_STARTUP_WAIT_DISARM_ACK;
    s_stm_startup.phase_ms = now_ms;
    s_stm_startup.disarm_ack = false;
    s_stm_startup.pong = false;

    ESP_LOGI(
        TAG,
        "TX UART1: %s,seq=%" PRIu32 " attempt=%u",
        command, seq, s_stm_startup.attempts);
}

static void stm_startup_retry(bool ping, uint64_t now_ms)
{
    if (now_ms - s_stm_startup.phase_ms <
        STM_STARTUP_RESPONSE_MS) {
        return;
    }

    if (s_stm_startup.attempts >= STM_STARTUP_MAX_ATTEMPTS) {
        stm_startup_fail(
            ping ? "no matching PONG" : "no matching DISARM ACK");
        return;
    }

    ++s_stm_startup.attempts;

    ESP_LOGW(
        TAG, "STARTUP: retry %s attempt=%u",
        ping ? "PING" : "DISARM",
        s_stm_startup.attempts);

    stm_startup_send_request(ping, now_ms);
}

static void stm_startup_step(uint64_t now_ms)
{
    switch (s_stm_startup.state) {
    case STM_STARTUP_SETTLE:
        if (now_ms - s_stm_startup.phase_ms <
            STM_STARTUP_SETTLE_MS) {
            break;
        }

        if (uart_write_bytes(STM_UART_PORT, WIFI_CONTROL_UART_CANCEL, 2) != 2) {
            stm_startup_fail("line cancel TX failed");
            break;
        }

        ESP_LOGI(TAG, "STARTUP: line cancel sent");
        s_stm_startup.state = STM_STARTUP_SYNC_WAIT;
        s_stm_startup.phase_ms = now_ms;
        break;

    case STM_STARTUP_SYNC_WAIT:
        if (now_ms - s_stm_startup.phase_ms <
            STM_STARTUP_SYNC_WAIT_MS) {
            break;
        }

        if (uart_flush_input(STM_UART_PORT) != ESP_OK) {
            stm_startup_fail("RX flush failed");
            break;
        }

        s_stm_rx_length = 0U;
        s_stm_discard_until_lf = false;
        s_stm_startup.attempts = 1U;
        stm_startup_send_request(false, now_ms);
        break;

    case STM_STARTUP_WAIT_DISARM_ACK:
        if (s_stm_startup.disarm_ack) {
            ESP_LOGI(TAG, "STARTUP: DISARM acknowledged");
            s_stm_startup.attempts = 1U;
            stm_startup_send_request(true, now_ms);
        } else {
            stm_startup_retry(false, now_ms);
        }
        break;

    case STM_STARTUP_WAIT_PONG:
        if (s_stm_startup.pong) {
            s_stm_startup.state = STM_STARTUP_READY;
            ESP_LOGI(
                TAG,
                "STARTUP READY: DISARM ACK and PONG verified");
        } else {
            stm_startup_retry(true, now_ms);
        }
        break;

    case STM_STARTUP_READY:
    case STM_STARTUP_FAILED:
    default:
        break;
    }
}

/* 아래 대기 정보와 seq는 UART 태스크만 사용한다. */
typedef struct {
    bool active;
    wifi_command_request_t request;
    uint32_t seq;
    uint64_t sent_ms;
} wifi_uart_pending_t;

static wifi_uart_pending_t s_wifi_uart_pending;
static uint64_t s_wifi_uart_next_seq;

/* One allocator for startup-reserved seq, W5 diagnostics and control frames. */
static bool wifi_uart_allocate_seq(uint32_t *out)
{
    while (s_wifi_uart_next_seq <= UINT32_MAX &&
        (s_wifi_uart_next_seq == s_stm_startup.disarm_seq || s_wifi_uart_next_seq == s_stm_startup.ping_seq)) {
        ++s_wifi_uart_next_seq;
    }
    if (s_wifi_uart_next_seq > UINT32_MAX) return false;
    *out = (uint32_t)s_wifi_uart_next_seq++;
    return true;
}

static void wifi_control_results_locked(void)
{
    wifi_control_executor_result_t value;
    if (wifi_control_executor_take_result(&s_control, &value)) {
        wifi_command_result_t result = {
            .request = {
                .type = value.request.type == WIFI_CONTROL_ARM ? WIFI_COMMAND_ARM : WIFI_COMMAND_CMD,
                .request_id = value.request.request_id,
                .expected_boot_id = value.request.expected_boot_id,
                .ws_session_id = value.request.ws_session_id
            },
            .seq = value.seq, .control_id = value.request.control_id
        };
        (void)snprintf(result.status, sizeof(result.status), "%s", value.status);
        if (xQueueSend(s_wifi_command_result_queue, &result, 0) != pdPASS) {
            wifi_control_executor_stop(&s_control, WIFI_CONTROL_REASON_OWNER_CLOSED, wifi_control_now());
        }
    }
    if (s_manual_stop_pending && (s_control.state.phase == WIFI_CONTROL_IDLE || s_control.state.phase == WIFI_CONTROL_BLOCKED)) {
        wifi_command_result_t result = {.request = s_manual_stop_request, .seq = s_manual_stop_seq};
        (void)snprintf(result.status, sizeof(result.status), "%s",
            s_control.state.phase == WIFI_CONTROL_IDLE ? "OK" : "STOP_UNCONFIRMED");
        (void)xQueueSend(s_wifi_command_result_queue, &result, 0);
        s_manual_stop_pending = false;
    }
    wifi_control_cleanup_locked();
}

/* UART_PARTIAL_TEST_BEGIN: all state is protected by s_stm_lock. */
typedef enum {
    UART_TEST_UNUSED, UART_TEST_QUEUED, UART_TEST_HOLD,
    UART_TEST_STOPPING, UART_TEST_DONE, UART_TEST_ABORTED
} uart_partial_test_phase_t;

static uart_partial_test_phase_t s_uart_test_phase;
static uint64_t s_uart_test_at_ms;
static bool s_uart_test_prefix_full;

/* Inserted inside UART_PARTIAL_TEST_BEGIN. Native tests compile these exact functions. */
typedef enum { WD_ARM, WD_ZERO, WD_TIMEOUT, WD_PROBE, WD_OBSERVE } uart_watchdog_phase_t;
static struct {
    uart_watchdog_phase_t phase;
    uint32_t seq[3], baseline_seq, drop, err, last_t_ms, ack_t_ms, cmd_t_ms, tel_floor;
    uint64_t started_ms, sent_ms, observed_ms;
    bool replied, proof, stop_confirmed;
    const char *problem;
} s_watchdog;

static bool wifi_watchdog_zero_locked(uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    return t->valid && now >= t->rx_ms && now - t->rx_ms < WIFI_CONTROL_TEL_MS &&
        (strcmp(t->state, "DISARMED") == 0 || strcmp(t->state, "ARMED") == 0) &&
        t->vx_mmps == 0 && t->w_mradps == 0 && t->left_pwm == 0 && t->right_pwm == 0 &&
        t->left_cps == 0 && t->right_cps == 0;
}

static bool wifi_uart_test_ready_locked(uint64_t now)
{
    const wifi_control_state_t *s = &s_control.state;
    return wifi_control_ready_locked() && s->phase == WIFI_CONTROL_IDLE &&
        !s_manual_stop_pending && s_wifi_command_owner_session_id == 0U &&
        !s_control.queued && !s_control.waiting && !s_control.prepared &&
        !s_control.have_result && s->have_tel && now >= s->tel_received_ms &&
        now - s->tel_received_ms < WIFI_CONTROL_TEL_MS &&
        s->tel.state == WIFI_CONTROL_STM_DISARMED &&
        s->tel.vx_mmps == 0 && s->tel.w_mradps == 0 &&
        s->tel.left_pwm == 0 && s->tel.right_pwm == 0 &&
        (WIFI_UART_PARTIAL_TEST_MODE != 3U || wifi_watchdog_zero_locked(now));
}

/* Reserve the prefix identity and ensure the next allocator call can still
 * provide a DISARM identity, including skipped startup-reserved values. */
static bool wifi_uart_test_sequence_locked(uint32_t *seq)
{
    if (!wifi_uart_allocate_seq(seq)) return false;
    while (s_wifi_uart_next_seq <= UINT32_MAX &&
        (s_wifi_uart_next_seq == s_stm_startup.disarm_seq ||
         s_wifi_uart_next_seq == s_stm_startup.ping_seq)) {
        ++s_wifi_uart_next_seq;
    }
    return s_wifi_uart_next_seq <= UINT32_MAX;
}

/* Manual stop / transport loss cancels a queued injection. A committed prefix
 * cannot be recalled; request the existing priority DISARM immediately. */
static void wifi_uart_test_cancel_locked(void)
{
    if (s_uart_test_phase == UART_TEST_QUEUED) {
        s_uart_test_phase = UART_TEST_ABORTED;
    } else if (s_uart_test_phase == UART_TEST_HOLD) {
        if (WIFI_UART_PARTIAL_TEST_MODE == 3U && s_watchdog.problem == NULL)
            s_watchdog.problem = "CANCELLED";
        s_uart_test_phase = UART_TEST_STOPPING;
        wifi_control_executor_stop(&s_control, WIFI_CONTROL_REASON_MANUAL_STOP,
                                   wifi_control_now());
        wifi_control_cleanup_locked();
    }
}

/* Body: decimal current boot_id only. HTTP queues; it never writes UART.
 * The 202 response means accepted, not prefix delivery or test success. */
static esp_err_t wifi_uart_test_post(httpd_req_t *req)
{
    if (WIFI_UART_PARTIAL_TEST_MODE == 0U) {
        httpd_resp_set_status(req, "404 Not Found");
        return httpd_resp_sendstr(req, "DISABLED");
    }
    char body[11];
    if (req->content_len <= 0 || req->content_len >= sizeof(body)) {
        httpd_resp_set_status(req, "400 Bad Request");
        return httpd_resp_sendstr(req, "BAD_INPUT");
    }
    size_t used = 0U;
    while (used < req->content_len) {
        const int got = httpd_req_recv(req, body + used, req->content_len - used);
        if (got <= 0) return ESP_FAIL; /* No retry, no queued side effect. */
        used += (size_t)got;
    }
    body[used] = '\0';
    uint32_t boot = 0U;
    const char *cursor = body;
    if (memchr(body, '\0', used) != NULL ||
        !wifi_command_parse_u32(&cursor, &boot) || *cursor != '\0') {
        httpd_resp_set_status(req, "400 Bad Request");
        return httpd_resp_sendstr(req, "BAD_INPUT");
    }
    const char *error = NULL;
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const uint64_t now = wifi_control_now();
    wifi_control_executor_poll(&s_control, wifi_control_ready_locked(), now);
    wifi_control_cleanup_locked();
    if (boot != s_boot_id) error = "BOOT_MISMATCH";
    else if (s_uart_test_phase != UART_TEST_UNUSED) error = "ALREADY_USED";
    else if (!wifi_uart_test_ready_locked(now)) error = "NOT_READY";
    else {
        s_uart_test_phase = UART_TEST_QUEUED;
        s_uart_test_at_ms = now;
    }
    xSemaphoreGive(s_stm_lock);
    httpd_resp_set_status(req, error != NULL ? "409 Conflict" : "202 Accepted");
    return httpd_resp_sendstr(req, error != NULL ? error : "QUEUED; check UART log and capture");
}

static void wifi_watchdog_stop_locked(const char *problem, uint64_t now)
{
    if (problem != NULL && s_watchdog.problem == NULL) s_watchdog.problem = problem;
    s_uart_test_phase = UART_TEST_STOPPING;
    wifi_control_executor_stop(&s_control, WIFI_CONTROL_REASON_MANUAL_STOP, now);
    wifi_control_cleanup_locked();
    ESP_LOGI(TAG, "AC-S06: cleanup proof=%u problem=%s", s_watchdog.proof ? 1U : 0U,
             s_watchdog.problem != NULL ? s_watchdog.problem : "NONE");
}

static bool wifi_watchdog_reply_locked(wifi_control_op_t op, uint32_t seq,
    bool ack, const char *code, uint32_t t_ms, uint64_t now)
{
    if (WIFI_UART_PARTIAL_TEST_MODE != 3U || s_uart_test_phase != UART_TEST_HOLD ||
        (s_watchdog.phase != WD_ARM && s_watchdog.phase != WD_ZERO &&
         s_watchdog.phase != WD_PROBE)) return false;
    const unsigned index = s_watchdog.phase == WD_ARM ? 0U :
                           s_watchdog.phase == WD_ZERO ? 1U : 2U;
    if (seq != s_watchdog.seq[index]) return false;
    const bool expected = op == (index == 0U ? WIFI_CONTROL_OP_ARM : WIFI_CONTROL_OP_CMD) &&
        (index < 2U ? ack : (!ack && code != NULL && strcmp(code, "NOT_ARMED") == 0));
    if (!expected || s_watchdog.replied || now < s_watchdog.sent_ms ||
        now - s_watchdog.sent_ms >= WIFI_CONTROL_ACK_MS || t_ms < s_watchdog.last_t_ms) {
        wifi_watchdog_stop_locked("BAD_OR_LATE_REPLY", now);
    } else {
        s_watchdog.replied = true;
        s_watchdog.ack_t_ms = t_ms;
        if (index == 1U) s_watchdog.cmd_t_ms = t_ms;
        ESP_LOGI(TAG, "AC-S06: reply step=%u seq=%" PRIu32 " %s t_ms=%" PRIu32,
                 index, seq, ack ? "ACK" : "NOT_ARMED", t_ms);
    }
    return true;
}

/* Same UART task as production, fixed zero frames only, no retries or auto re-arm.
 * The production owner remains IDLE: its early source-loss DISARM would otherwise
 * preempt the STM's 300 ms watchdog. Normal ingress/tickets stay disabled in mode 3. */
static void wifi_watchdog_step(void)
{
    char frame[WIFI_CONTROL_UART_FRAME_SIZE];
    int length = 0, index = -1;
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const uint64_t now = wifi_control_now();
    const stm_telemetry_t *t = &s_stm_telemetry;
    wifi_control_executor_poll(&s_control, wifi_control_ready_locked(), now);
    wifi_control_cleanup_locked();
    if (s_uart_test_phase == UART_TEST_QUEUED) {
        if (now < s_uart_test_at_ms || now - s_uart_test_at_ms >= WIFI_CONTROL_QUEUE_MS ||
            !wifi_uart_test_ready_locked(now) || strcmp(t->state, "DISARMED") != 0 ||
            t->err == UINT32_MAX || t->t_ms > UINT32_MAX - 2000U) {
            s_uart_test_phase = UART_TEST_ABORTED;
            ESP_LOGW(TAG, "AC-S06: not sent (expired/not ready/counter boundary)");
        } else {
            memset(&s_watchdog, 0, sizeof(s_watchdog));
            bool allocated = true;
            for (unsigned i = 0U; i < 3U && allocated; ++i)
                allocated = wifi_uart_test_sequence_locked(&s_watchdog.seq[i]);
            if (!allocated) {
                s_uart_test_phase = UART_TEST_ABORTED;
                ESP_LOGW(TAG, "AC-S06: not sent (sequence exhausted)");
            } else {
                s_watchdog.started_ms = now;
                s_watchdog.baseline_seq = t->last_seq;
                s_watchdog.drop = t->drop; s_watchdog.err = t->err;
                s_watchdog.last_t_ms = t->t_ms;
                s_uart_test_phase = UART_TEST_HOLD;
                index = 0;
            }
        }
    } else if (s_uart_test_phase == UART_TEST_HOLD) {
        const bool armed = strcmp(t->state, "ARMED") == 0;
        const bool timed_out = strcmp(t->state, "DISARMED") == 0 &&
            strcmp(t->reason, "CMD_TIMEOUT") == 0 && t->last_seq == s_watchdog.seq[1] &&
            t->t_ms >= s_watchdog.cmd_t_ms &&
            t->command_age_ms >= 300U && t->command_age_ms != UINT32_MAX;
        /* command_age_ms is measured from CMD acceptance. ACK t_ms can be a
         * later HAL tick; subtracting it would falsely reject the 300 ms edge. */
        const bool probing = s_watchdog.phase == WD_PROBE || s_watchdog.phase == WD_OBSERVE;
        if (!wifi_control_ready_locked() || s_control.state.phase != WIFI_CONTROL_IDLE ||
            s_manual_stop_pending || s_wifi_command_owner_session_id != 0U ||
            s_control.queued || s_control.waiting || s_control.prepared || s_control.have_result ||
            !wifi_watchdog_zero_locked(now) || now < s_watchdog.started_ms ||
            now - s_watchdog.started_ms >= 2000U || t->t_ms < s_watchdog.last_t_ms ||
            t->drop != s_watchdog.drop ||
            (t->err != s_watchdog.err && (!probing || t->err != s_watchdog.err + 1U))) {
            wifi_watchdog_stop_locked("STATE_FRESHNESS_OUTPUT_OR_COUNTER", now);
        } else {
            s_watchdog.last_t_ms = t->t_ms;
            const bool tel_after_tx = s_stm_tel_count != s_watchdog.tel_floor &&
                t->rx_ms >= s_watchdog.sent_ms && t->t_ms >= s_watchdog.ack_t_ms;
            if ((s_watchdog.phase == WD_ARM || s_watchdog.phase == WD_ZERO ||
                 s_watchdog.phase == WD_PROBE) && !s_watchdog.replied &&
                now - s_watchdog.sent_ms >= WIFI_CONTROL_ACK_MS) {
                wifi_watchdog_stop_locked("REPLY_TIMEOUT", now);
            } else if (s_watchdog.phase == WD_ARM) {
                if ((armed && (t->last_seq != s_watchdog.seq[0] || strcmp(t->reason, "NONE") != 0)) ||
                    (!armed && t->last_seq != s_watchdog.baseline_seq))
                    wifi_watchdog_stop_locked("ARM_STATE_MISMATCH", now);
                else if (s_watchdog.replied && tel_after_tx && armed) index = 1;
                else if (now - s_watchdog.sent_ms >= 250U)
                    wifi_watchdog_stop_locked("ARM_TEL_TIMEOUT", now);
            } else if (s_watchdog.phase == WD_ZERO) {
                if (!armed || strcmp(t->reason, "NONE") != 0 ||
                    (t->last_seq != s_watchdog.seq[0] && t->last_seq != s_watchdog.seq[1]))
                    wifi_watchdog_stop_locked("ZERO_STATE_MISMATCH", now);
                else if (s_watchdog.replied && tel_after_tx && t->last_seq == s_watchdog.seq[1] &&
                         t->command_age_ms < 300U) {
                    s_watchdog.phase = WD_TIMEOUT;
                    ESP_LOGI(TAG, "AC-S06: zero accepted; waiting CMD_TIMEOUT seq=%" PRIu32, t->last_seq);
                } else if (now - s_watchdog.sent_ms >= 250U)
                    wifi_watchdog_stop_locked("ZERO_TEL_TIMEOUT", now);
            } else if (s_watchdog.phase == WD_TIMEOUT) {
                if (timed_out) {
                    ESP_LOGI(TAG, "AC-S06: CMD_TIMEOUT seq=%" PRIu32 " age=%" PRIu32,
                             t->last_seq, t->command_age_ms);
                    index = 2;
                } else if (!armed || t->last_seq != s_watchdog.seq[1] ||
                           strcmp(t->reason, "NONE") != 0 || t->command_age_ms >= 300U ||
                           now - s_watchdog.sent_ms >= 700U)
                    wifi_watchdog_stop_locked("EXPECTED_CMD_TIMEOUT_MISSING", now);
            } else if (probing) {
                if (!timed_out) wifi_watchdog_stop_locked("CMD_REARMED_OR_STATE_CHANGED", now);
                else if (s_watchdog.phase == WD_PROBE && s_watchdog.replied && tel_after_tx &&
                         t->err == s_watchdog.err + 1U) {
                    s_watchdog.phase = WD_OBSERVE;
                    s_watchdog.observed_ms = now;
                    s_watchdog.tel_floor = s_stm_tel_count;
                } else if (s_watchdog.phase == WD_PROBE && now - s_watchdog.sent_ms >= 250U)
                    wifi_watchdog_stop_locked("REJECTION_TEL_TIMEOUT", now);
                else if (s_watchdog.phase == WD_OBSERVE && t->err != s_watchdog.err + 1U)
                    wifi_watchdog_stop_locked("ERROR_COUNTER_CHANGED", now);
                else if (s_watchdog.phase == WD_OBSERVE && now - s_watchdog.observed_ms >= 200U &&
                         s_stm_tel_count - s_watchdog.tel_floor >= 2U) {
                    s_watchdog.proof = true;
                    wifi_watchdog_stop_locked(NULL, now);
                }
            }
        }
    } else if (s_uart_test_phase == UART_TEST_STOPPING &&
               (s_control.state.phase == WIFI_CONTROL_IDLE || s_control.state.phase == WIFI_CONTROL_BLOCKED)) {
        const bool stopped = s_control.state.phase == WIFI_CONTROL_IDLE &&
            wifi_watchdog_zero_locked(now) && strcmp(t->state, "DISARMED") == 0 &&
            strcmp(t->reason, "DISARM") == 0 && t->last_seq == s_control.state.confirm_seq &&
            t->t_ms >= s_watchdog.last_t_ms && t->drop == s_watchdog.drop &&
            t->err == s_watchdog.err + 1U;
        s_watchdog.stop_confirmed = stopped;
        if (!stopped && s_watchdog.problem == NULL) s_watchdog.problem = "CLEANUP_UNCONFIRMED";
        s_uart_test_phase = UART_TEST_DONE;
        ESP_LOGI(TAG, "AC-S06: end checks_ok=%u stop_confirmed=%u problem=%s; capture and manual re-arm review required",
            s_watchdog.proof && s_watchdog.problem == NULL && stopped ? 1U : 0U,
            stopped ? 1U : 0U, s_watchdog.problem != NULL ? s_watchdog.problem : "NONE");
    }
    if (index >= 0 && s_uart_test_phase == UART_TEST_HOLD) {
        s_watchdog.phase = index == 0 ? WD_ARM : index == 1 ? WD_ZERO : WD_PROBE;
        s_watchdog.replied = false; s_watchdog.ack_t_ms = 0U;
        s_watchdog.sent_ms = now; s_watchdog.tel_floor = s_stm_tel_count;
        length = index == 0 ? snprintf(frame, sizeof(frame), "ARM,seq=%" PRIu32 "\n", s_watchdog.seq[index]) :
            snprintf(frame, sizeof(frame), "CMD,seq=%" PRIu32 ",vx_mmps=0,w_mradps=0,timeout_ms=300\n", s_watchdog.seq[index]);
        if (length <= 0 || (size_t)length >= sizeof(frame)) {
            length = 0; wifi_watchdog_stop_locked("FORMAT_FAILED", now);
        }
    }
    xSemaphoreGive(s_stm_lock);
    if (length <= 0) return;
    /* A concurrent manual stop cannot retract this committed frame. The existing
     * priority CAN+LF/DISARM follows; no subsequent test frame is committed. */
    const int written = uart_write_bytes(STM_UART_PORT, frame, (size_t)length);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    if (written != length && s_uart_test_phase == UART_TEST_HOLD)
        wifi_watchdog_stop_locked("SHORT_WRITE", wifi_control_now());
    xSemaphoreGive(s_stm_lock);
    ESP_LOGI(TAG, "AC-S06: TX step=%d seq=%" PRIu32 " written=%d/%d", index,
             s_watchdog.seq[index], written, length);
}

/* Called only by stm_uart_rx_task, before normal control/command dispatch.
 * Fixed prefix -> 100 ms receive/poll interval -> existing CAN+LF DISARM.
 * No raw input, no LF-only flush, no retry, no new UART writer task. */
static void wifi_uart_test_step(void)
{
    if (WIFI_UART_PARTIAL_TEST_MODE == 0U) return;
    if (WIFI_UART_PARTIAL_TEST_MODE == 3U) { wifi_watchdog_step(); return; }
    char prefix[32];
    int length = 0;
    uint32_t seq = 0U;
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const uint64_t now = wifi_control_now();
    wifi_control_executor_poll(&s_control, wifi_control_ready_locked(), now);
    wifi_control_cleanup_locked();
    if (s_uart_test_phase == UART_TEST_QUEUED) {
        if (now < s_uart_test_at_ms || now - s_uart_test_at_ms >= WIFI_CONTROL_QUEUE_MS ||
            !wifi_uart_test_ready_locked(now) || !wifi_uart_test_sequence_locked(&seq)) {
            s_uart_test_phase = UART_TEST_ABORTED;
            ESP_LOGW(TAG, "UART TEST: not sent (expired/not ready/sequence exhausted)");
        } else {
            length = WIFI_UART_PARTIAL_TEST_MODE == 1U ?
                snprintf(prefix, sizeof(prefix), "CMD,seq=") :
                snprintf(prefix, sizeof(prefix), "ARM,seq=%" PRIu32, seq);
            /* The fixed strings plus uint32_t always fit prefix[32]. */
            s_uart_test_phase = UART_TEST_HOLD;
            s_uart_test_at_ms = now;
        }
    } else if (s_uart_test_phase == UART_TEST_HOLD) {
        if (!wifi_uart_test_ready_locked(now) || now < s_uart_test_at_ms ||
            now - s_uart_test_at_ms >= 100U) {
            s_uart_test_phase = UART_TEST_STOPPING;
            wifi_control_executor_stop(&s_control, WIFI_CONTROL_REASON_MANUAL_STOP, now);
            wifi_control_cleanup_locked();
        }
    } else if (s_uart_test_phase == UART_TEST_STOPPING) {
        if (s_control.state.phase == WIFI_CONTROL_IDLE ||
            s_control.state.phase == WIFI_CONTROL_BLOCKED) {
            s_uart_test_phase = UART_TEST_DONE;
            ESP_LOGI(TAG, "UART TEST: end prefix_full=%u stop_confirmed=%u; capture review required",
                     s_uart_test_prefix_full ? 1U : 0U,
                     s_control.state.phase == WIFI_CONTROL_IDLE ? 1U : 0U);
        }
    }
    xSemaphoreGive(s_stm_lock);
    if (length <= 0) return;

    /* Commit point is above, under the lock, just like executor take_tx.
     * A concurrent DISARM may cancel the hold, but cannot retract these bytes. */
    const int written = uart_write_bytes(STM_UART_PORT, prefix, (size_t)length);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    s_uart_test_prefix_full = written == length;
    if (s_uart_test_phase == UART_TEST_HOLD) {
        s_uart_test_at_ms = wifi_control_now();
        if (!s_uart_test_prefix_full) wifi_uart_test_cancel_locked();
    }
    xSemaphoreGive(s_stm_lock);
    ESP_LOGI(TAG, "UART TEST: mode=%u reserved_seq=%" PRIu32 " prefix=%s written=%d/%d NO_LF",
             (unsigned)WIFI_UART_PARTIAL_TEST_MODE, seq, prefix, written, length);
}
/* UART_PARTIAL_TEST_END */

/* Nonblocking state progress. Physical writes occur only here or W5/startup. */
static void wifi_control_step(void)
{
    wifi_control_tx_t tx;
    bool have_tx = false;
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    wifi_control_executor_poll(&s_control, wifi_control_ready_locked(), wifi_control_now());
    wifi_control_cleanup_locked();
    wifi_control_results_locked();
    if (!s_control.prepared && (s_control.queued || s_control.state.need_disarm)) {
        uint32_t seq;
        if (wifi_uart_allocate_seq(&seq)) {
            have_tx = wifi_control_executor_take_tx(&s_control, seq, wifi_control_now(), &tx);
            if (have_tx && tx.op == WIFI_CONTROL_OP_DISARM && s_manual_stop_pending) s_manual_stop_seq = seq;
        } else {
            wifi_control_executor_stop(&s_control, WIFI_CONTROL_REASON_TX_FAILED, wifi_control_now());
            wifi_control_cleanup_locked();
        }
    }
    xSemaphoreGive(s_stm_lock);
    if (!have_tx) return;
    /* take_tx commits this frame. A concurrent close may cancel future input,
     * but cannot retract this committed/in-flight UART write. DISARM follows. */
    const int written = uart_write_bytes(STM_UART_PORT, tx.bytes, tx.length);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    (void)wifi_control_executor_tx_complete(&s_control, written, wifi_control_now());
    wifi_control_results_locked();
    xSemaphoreGive(s_stm_lock);
    ESP_LOGI(TAG, "CONTROL TX: op=%u seq=%" PRIu32 " written=%d/%u",
        (unsigned)tx.op, tx.seq, written, (unsigned)tx.length);
}

static bool wifi_control_handle_response(const char *line)
{
    const bool ack = strncmp(line, "ACK,", 4U) == 0;
    const bool error = strncmp(line, "ERR,", 4U) == 0;
    if (!ack && !error) return false;
    const size_t length = strlen(line);
    unsigned commas = 0U;
    for (const char *p = line; *p != '\0'; ++p) if (*p == ',') ++commas;
    uint32_t seq, t_ms;
    char type[16], code[32];
    if (length == 0U || line[length - 1U] == ',' || strstr(line, ",,") != NULL ||
        commas != (ack ? 3U : 4U) || !stm_parse_u32_field(line, "seq=", &seq) ||
        !stm_parse_u32_field(line, "t_ms=", &t_ms) ||
        !stm_parse_text_field(line, "type=", type, sizeof(type)) ||
        (error && !stm_parse_text_field(line, "code=", code, sizeof(code)))) return false;
    wifi_control_op_t op;
    if (strcmp(type, "ARM") == 0) op = WIFI_CONTROL_OP_ARM;
    else if (strcmp(type, "CMD") == 0) op = WIFI_CONTROL_OP_CMD;
    else if (strcmp(type, "DISARM") == 0) op = WIFI_CONTROL_OP_DISARM;
    else return false;
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const bool test_matched = wifi_watchdog_reply_locked(op, seq, ack,
        ack ? NULL : code, t_ms, wifi_control_now());
    const bool matched = test_matched ||
        wifi_control_executor_reply(&s_control, op, seq, ack, t_ms, wifi_control_now());
    wifi_control_results_locked();
    xSemaphoreGive(s_stm_lock);
    if (matched) ESP_LOGI(TAG, "CONTROL RX MATCH: %s seq=%" PRIu32, type, seq);
    return matched;
}


/* 요청을 끝내고, 살아 있는 소유 연결의 결과만 큐에 복사한다. */
static void wifi_command_finish(const char *status)
{
    if (!s_wifi_uart_pending.active) {
        return;
    }

    const wifi_command_request_t request = s_wifi_uart_pending.request;
    wifi_command_result_t result = {
        .request = request,
        .seq = s_wifi_uart_pending.seq
    };
    const int length = snprintf(result.status, sizeof(result.status), "%s", status);

    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const bool owned = s_wifi_command_owner_session_id == request.ws_session_id;
    bool result_queued = false;

    if (owned) {
        /* 기다리지 않고 값만 복사한다. 네트워크 송신은 HTTP 태스크의 역할이다. */
        if (length >= 0 && (size_t)length < sizeof(result.status)) {
            result_queued = xQueueSend(s_wifi_command_result_queue, &result, 0) == pdPASS;
        }
        s_wifi_command_owner_session_id = 0U;
    }
    xSemaphoreGive(s_stm_lock);

    s_wifi_uart_pending.active = false;

    ESP_LOGI(
        TAG,
        "W5 RESULT: request=%" PRIu32 " session=%" PRIu32
        " seq=%" PRIu32 " status=%s",
        request.request_id, request.ws_session_id,
        result.seq, owned ? status : "CONNECTION_CLOSED");

    if (owned && !result_queued) {
        ESP_LOGW(TAG, "W5 result queue unavailable; request=%" PRIu32, request.request_id);
    }
}

/* 기다리며 멈추는 함수가 아니라, 대기 요청이 유효한지 확인한다. */
static bool wifi_command_pending_valid(void)
{
    if (!s_wifi_uart_pending.active) {
        return false;
    }

    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const bool owned =
        s_wifi_command_owner_session_id ==
            s_wifi_uart_pending.request.ws_session_id;
    xSemaphoreGive(s_stm_lock);

    if (!owned) {
        wifi_command_finish("CONNECTION_CLOSED");
        return false;
    }

    const uint64_t now_ms =
        (uint64_t)esp_timer_get_time() / 1000U;
    
    if (now_ms - s_wifi_uart_pending.sent_ms >=
        WIFI_COMMAND_RESPONSE_MS) {
        wifi_command_finish("TIMEOUT");
        return false;
    }

    return true;
}

/* UART 수신 루프에서 호출: 대기 요청 점검 또는 새 요청 한 개 송신. */
static void wifi_command_step(void)
{
    if (s_wifi_uart_pending.active) {
        (void)wifi_command_pending_valid();
        return;
    }

    if (s_stm_startup.state != STM_STARTUP_READY &&
        s_stm_startup.state != STM_STARTUP_FAILED) {
        return;
    }

    wifi_command_request_t request = {0};

    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const BaseType_t received = xQueueReceive(
        s_wifi_command_queue, &request, 0);
    const bool owned =
        received == pdPASS && request.ws_session_id != 0U &&
        s_wifi_command_owner_session_id == request.ws_session_id;
    xSemaphoreGive(s_stm_lock);

    if (received != pdPASS || !owned) {
        return;
    }

    s_wifi_uart_pending = (wifi_uart_pending_t) {
        .active = true,
        .request = request
    };

    if (request.expected_boot_id != s_boot_id) {
        wifi_command_finish("BOOT_MISMATCH");
        return;
    }

    if (request.type != WIFI_COMMAND_PING &&
        request.type != WIFI_COMMAND_DISARM) {
        wifi_command_finish("UNSUPPORTED");
        return;
    }

    if (!wifi_uart_allocate_seq(&s_wifi_uart_pending.seq)) {
        wifi_command_finish("SEQ_EXHAUSTED");
        return;
    }

    const char *command =
        wifi_command_name(request.type);
    char line[48];
    const int length = snprintf(
        line, sizeof(line),
        "%s%s,seq=%" PRIu32 "\n",
        request.type == WIFI_COMMAND_DISARM ? WIFI_CONTROL_UART_CANCEL : "",
        command, s_wifi_uart_pending.seq);

    if (length <= 0 || (size_t)length >= sizeof(line)) {
        wifi_command_finish("FORMAT_ERROR");
        return;
    }

    /* 송신 직전에 연결 소유권과 요청 나이를 다시 확인한다. */
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const bool still_owned = s_wifi_command_owner_session_id == request.ws_session_id;
    const uint64_t now_ms = (uint64_t)esp_timer_get_time() / 1000U;
    const bool expired = now_ms - request.accepted_ms >= WIFI_COMMAND_RESPONSE_MS;
    xSemaphoreGive(s_stm_lock);
    int written = -1;
    if (still_owned && !expired) {
        s_wifi_uart_pending.sent_ms = now_ms;
        written = uart_write_bytes(STM_UART_PORT, line, (size_t)length);
    }

    if (!still_owned) {
        wifi_command_finish("CONNECTION_CLOSED");
    } else if (expired) {
        wifi_command_finish("QUEUE_EXPIRED");
    } else if (written != length) {
        wifi_command_finish("TX_ERROR");
    } else {
        ESP_LOGI(TAG, "W5 TX UART1: %s,seq=%" PRIu32 " request=%" PRIu32 " session=%" PRIu32,
            command, s_wifi_uart_pending.seq, request.request_id, request.ws_session_id);
    }
}

/* 사용자 요청의 ACK/PONG/ERR만 처리한다. TEL은 기존 경로로 보낸다. */
static bool wifi_command_handle_response(const char *line)
{
    const bool pong = strncmp(line, "PONG,", 5U) == 0;
    const bool ack = strncmp(line, "ACK,", 4U) == 0;
    const bool error = strncmp(line, "ERR,", 4U) == 0;

    if (!s_wifi_uart_pending.active || (!pong && !ack && !error)) {
        return false;
    }

    /* 이미 제한 시간이 지난 응답은 성공으로 인정하지 않는다. */
    if (!wifi_command_pending_valid()) {
        return true;
    }

    unsigned commas = 0U;
    for (const char *pos = line; *pos != '\0'; ++pos) {
        if (*pos == ',') {
            ++commas;
        }
    }

    const unsigned expected_commas = pong ? 2U : (ack ? 3U : 4U);
    const size_t length = strlen(line);
    uint32_t seq;
    uint32_t stm_time_ms;
    char type[16];
    char code[32];

    if (line[length - 1U] == ',' || strstr(line, ",,") != NULL ||
        commas != expected_commas ||
        !stm_parse_u32_field(line, "seq=", &seq) ||
        !stm_parse_u32_field(line, "t_ms=", &stm_time_ms) ||
        ((ack || error) && !stm_parse_text_field(line, "type=", type, sizeof(type))) ||
        (error && !stm_parse_text_field(line, "code=", code, sizeof(code)))) {
        ESP_LOGW(TAG, "W5 ignored: malformed UART response");
        return true;
    }

    if (seq != s_wifi_uart_pending.seq) {
        ESP_LOGW(TAG, "W5 ignored: non-matching seq=%" PRIu32, seq);
        return true;
    }

    const bool ping_request = s_wifi_uart_pending.request.type == WIFI_COMMAND_PING;
    const char *expected_type = ping_request ? "PING" : "DISARM";

    if (error && strcmp(type, expected_type) == 0) {
        ESP_LOGW(TAG, "W5 STM ERR: seq=%" PRIu32 " code=%s", seq, code);
        wifi_command_finish("STM_ERROR");
    } else if ((pong && ping_request) ||
               (ack && !ping_request && strcmp(type, "DISARM") == 0)) {
        ESP_LOGI(TAG, "W5 RX MATCH: seq=%" PRIu32 " t_ms=%" PRIu32, seq, stm_time_ms);
        wifi_command_finish("OK");
    } else {
        ESP_LOGW(TAG, "W5 ignored: response type does not match request");
    }

    return true;
}

/* ACK/PONG이면 처리 후 true, 다른 프레임이면 false를 반환한다. */
static bool stm_startup_handle_response(const char *line)
{
    const bool ack = strncmp(line, "ACK,", 4) == 0;
    const bool pong = strncmp(line, "PONG,", 5) == 0;

    if (!ack && !pong) {
        return false;
    }

    const size_t length = strlen(line);
    if (line[length - 1U] == ',' ||
        strstr(line, ",,") != NULL) {
        ESP_LOGW(TAG, "STARTUP: malformed response: %s", line);
        return true;
    }

    uint32_t seq;
    char type[16];

    if (!stm_parse_u32_field(line, "seq=", &seq) ||
        (ack && !stm_parse_text_field(
            line, "type=", type, sizeof(type)))) {
        ESP_LOGW(TAG, "STARTUP: response parse rejected: %s", line);
        return true;
    }

    if (ack) {
        ESP_LOGI(
            TAG, "RX ACK: seq=%" PRIu32 " type=%s",
            seq, type);

        if (s_stm_startup.state == STM_STARTUP_WAIT_DISARM_ACK &&
            seq == s_stm_startup.disarm_seq &&
            strcmp(type, "DISARM") == 0) {
            s_stm_startup.disarm_ack = true;
        } else {
            ESP_LOGW(TAG, "STARTUP: ignored non-matching ACK");
        }
    } else {
        ESP_LOGI(TAG, "RX PONG: seq=%" PRIu32, seq);

        if (s_stm_startup.state == STM_STARTUP_WAIT_PONG &&
            seq == s_stm_startup.ping_seq) {
            s_stm_startup.pong = true;
        } else {
            ESP_LOGW(TAG, "STARTUP: ignored non-matching PONG");
        }
    }

    return true;
}

static void stm_accept_gyro(const char *line)
{
    stm_gyro_t gyro = {0};
    unsigned fields = 0U;
    for (const char *p = line; *p; ++p) {
        if (*p == ',') {
            ++fields;
        }
    }
    if (fields != 5U ||
        !stm_parse_u32_field(line, "rx_ms=", &gyro.rx_ms) ||
        !stm_parse_u32_field(line, "seq=", &gyro.seq) || gyro.seq > UINT8_MAX ||
        !stm_parse_i32_field(line, "x_mrad_s=", &gyro.x) ||
        !stm_parse_i32_field(line, "y_mrad_s=", &gyro.y) ||
        !stm_parse_i32_field(line, "z_mrad_s=", &gyro.z) ||
        gyro.x < -64000 || gyro.x > 63998 ||
        gyro.y < -64000 || gyro.y > 63998 ||
        gyro.z < -64000 || gyro.z > 63998) {
        return;
    }

    gyro.received_ms = (uint64_t)esp_timer_get_time() / 1000U;
    gyro.valid = true;
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const uint32_t delta = gyro.rx_ms - s_stm_gyro.rx_ms;
    if (!s_stm_gyro.valid || (delta > 0U && delta <= INT32_MAX)) {
        s_stm_gyro = gyro;
    }
    xSemaphoreGive(s_stm_lock);
}

#if TMR_ESP_DUTY_BENCH_ENABLED
/* 시험 상태와 UART 순번은 수신 태스크 하나가 관리한다. */
static int preview_write(int port, const char *line, int n);

typedef struct {
    int32_t lc, rc;
    uint16_t ms, applied, left, right;
    uint8_t source, lp, rp;
} room_row_t;

static struct {
    dp_phase_t phase;
    dp_plan_t plan;
    uint32_t base, arm_tick, start_tick, last_ack_tick, last_tel_tick, drop, err;
    unsigned corrections;
    room_row_t rows[47];
    bool saw230;
    uint32_t first_pwm;
    unsigned cap_left, cap_right;
    uint32_t corrected_at;
    bool witnessed;
    int32_t left, right, previous_left, previous_right, lc, rc;
    uint64_t sent_at, start_at, last_tel_at;
    bool waiting, calculated, sample_ready;
    int expected;
    uint32_t point_tick, points, keeps, sides, since;
    bool quiet, echoed;
    int point_value, previous_value;
    uint64_t point_at;
    uint64_t misses; // bit 0 = 40‰, bit 60 = 100‰. Only completed search steps count.
    const char *failure;
    bool off_seen, have_zero;
    uint32_t zero_tick;
    uint64_t zero_at;
    int64_t zero_left, zero_right;
} dp;

static bool dp_active(void)
{
    return dp.phase >= DP_SELECT && dp.phase <= DP_STOP_TEL;
}

static void dp_cancel(const char *reason)
{
    if (!dp_active()) return;
    if (!dp.failure) dp.failure = reason;
    /* Stop is sent once, even if a late reply or a second cancel arrives. */
    if (dp.phase < DP_STOP) {
        dp.phase = DP_STOP;
        dp.waiting = false;
    }
}

static bool dp_zero(const stm_telemetry_t *t)
{
    return t->valid && !t->left_pwm && !t->right_pwm &&
        !t->vx_mmps && !t->w_mradps && !t->left_cps && !t->right_cps;
}

static bool dp_down(dp_mode_t mode)
{
    return mode==DP_DOWN || mode==DP_RESTART_DOWN;
}

static bool dp_restarts(dp_mode_t mode)
{
    return mode==DP_RESTART || mode==DP_RESTART_DOWN || mode==DP_SEEK_STEP;
}

static bool dp_seeking(dp_mode_t mode)
{
    return mode==DP_SEEK || mode==DP_SEEK_STEP;
}

/* The search is opt-in. Never grant its no-start exception to general plans. */
#ifndef SPEED_WIRE_69_H
#define SPEED_WIRE_69_H
#include <stdbool.h>
#ifndef TMR_TAGS70_H
#define TMR_TAGS70_H
#include <stddef.h>

/* Explicit tags. An uninitialized transaction cannot fall back to OFF. */
enum { MODE70_OFF = 'O', MODE70_P = 'P', MODE70_PI = 'I', MODE104_SPLIT = 'J',
       MODE107_R280 = 'K', MODE107_R230 = 'L', MODE114_ROOM = 'N' };

static inline const char *name70(char mode)
{
    switch (mode) {
        case MODE70_OFF: return "OFF";
        case MODE70_P: return "P";
        case MODE70_PI: return "PI";
        case MODE104_SPLIT: return "PI_PAIR";
        case MODE107_R280: return "PI_R280";
        case MODE107_R230: return "PI_R230";
        case MODE114_ROOM: return "PI_ROOM";
        default: return NULL;
    }
}

/* Forward-only targets. Epoch = first nonzero DUTY_POINT, not ARM or KEEP. */
typedef struct { uint16_t id, left, right; } room_goal_t;

static inline room_goal_t room114(uint32_t ms)
{
    static const uint16_t path[30][3] = {
        {2597, 381, 500}, {2677, 434, 500}, {2758, 493, 500},
        {2838, 500, 463}, {2918, 500, 432}, {2999, 500, 425},
        {3079, 500, 403}, {3160, 500, 384}, {3240, 500, 376},
        {3321, 500, 368}, {3402, 500, 356}, {3482, 500, 357},
        {3562, 500, 345}, {3643, 500, 338}, {3723, 500, 323},
        {3804, 500, 318}, {3885, 500, 313}, {3967, 500, 305},
        {4048, 500, 300}, {4128, 500, 286}, {4208, 500, 271},
        {4288, 500, 278}, {4368, 500, 277}, {4448, 500, 281},
        {4529, 500, 256}, {4610, 500, 243}, {4691, 500, 230},
        {4771, 500, 249}, {4852, 500, 289}, {4933, 500, 277},
    };
    if (ms >= 5000U) return (room_goal_t){0, 0, 0};
    if (ms < path[0][0]) {
        unsigned left = ms < 1000U ? 500U :
                        ms >= 1700U ? 383U : 500U - 15U * (ms / 100U - 9U);
        return (room_goal_t){0, (uint16_t)left, 500};
    }
    unsigned i = 0;
    while (i + 1U < 30U && path[i + 1U][0] <= ms) ++i;
    return (room_goal_t){(uint16_t)(143U + i), path[i][1], path[i][2]};
}

/* One tag per fixed forward profile. Other modes cannot request a split. */
static inline int split_floor107(char mode)
{
    switch (mode) {
    case MODE104_SPLIT: return 320;
    case MODE107_R280: return 280;
    case MODE107_R230: return 230;
    default: return 0;
    }
}

/* Index zero is the shared start. Advance only on committed DRIVE reports. */
static inline int right_goal107(char mode, unsigned index)
{
    int minimum = split_floor107(mode);
    if (!minimum || index >= 18U) return minimum;
    int next = 500 - 15 * (int)index;
    return next < minimum ? minimum : next;
}

#endif
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* Split ramps always start with both goals at +500 CPS. */
static bool target69(int cps, char mode)
{
    if (mode == MODE114_ROOM || split_floor107(mode)) return cps == 500;
    if (cps == 500) return mode == MODE70_PI;
    return cps == 280 || cps == 300 || cps == 320 || cps == -280 || cps == -300 || cps == -320;
}

static const char *prefix69(const char *line, int *cps, char *mode)
{
    *mode = 0;
    if (!name70(line[0]) || line[1] != ',') return line;
    /* Only the five-second speed protocol has a literal duration field. */
    if (line[2] != '5' || line[3] != ',') return NULL;
    *mode = line[0];
    const char *p = line + 4;
    int sign = *p == '-' ? -1 : 1;
    if (sign < 0) ++p;
    int n = 0;
    for (unsigned i = 0; i < 3; ++i) {
        if (*p < '0' || *p > '9') return NULL;
        n = 10*n + (*p++ - '0');
    }
    if (*p != ',' || !target69(sign*n, *mode)) return NULL;
    *cps = sign*n;
    return p+1;
}
#endif
/* F5 = forward 120 permille for 5 s. Reject the old 1 s tag "12". */
enum { PAIR_FORWARD_12 = 5, FORWARD_12_PM = 120 };

static const char *tracks91(unsigned id)
{
    static const char *const allowed[] = {"", "FF", "RR", "RF", "FR", "F5"};
    return id <= PAIR_FORWARD_12 ? allowed[id] : "";
}

static unsigned parse91(const char *text)
{
    for (unsigned i = 1; i <= PAIR_FORWARD_12; ++i)
        if (!strncmp(text, tracks91(i), 2)) return i;
    return 0;
}

static bool opposite91(unsigned id)
{
    return id == 3U || id == 4U;
}

static int left91(unsigned id)
{
    return id == 1U || id == 4U || id == PAIR_FORWARD_12 ? 1 : -1;
}

static uint16_t pair_level96(unsigned id)
{
    if (id == PAIR_FORWARD_12) return FORWARD_12_PM;
    return id >= 1U && id <= 4U ? 90U : 0U;
}

static bool dp_search_valid(dp_plan_t plan)
{
    if (plan.pair91) {
        const uint16_t level = pair_level96(plan.pair91);
        return level && !plan.speed_cps && !plan.ctl && plan.mode == DP_DOWN &&
               plan.target == DP_BOTH && plan.direction == left91(plan.pair91) &&
               plan.low == level && plan.high == level && plan.step == 1U;
    }
    if (plan.speed_cps)
        return name70(plan.ctl) && target69(plan.speed_cps, plan.ctl) && plan.mode==DP_DOWN && plan.target==DP_BOTH &&
            plan.direction==(plan.speed_cps>0 ? 1 : -1) &&
            plan.low==((plan.speed_cps==300 || plan.speed_cps==320 || plan.speed_cps==500) ? 90U : 70U) &&
            plan.high==plan.low && plan.step==1;
    return !dp_seeking(plan.mode) ||
           ((plan.target==DP_LEFT || plan.target==DP_RIGHT) && plan.direction==-1 &&
            plan.low==40U && plan.high==100U && plan.step==1U);
}

/* Exclusive control of the UART also reserves all the sequence numbers for this trial. */
static bool dp_begin(dp_plan_t plan, const stm_telemetry_t *t,
                     uint64_t now, bool exclusive)
{
    if (!exclusive || dp.phase != DP_IDLE || s_stm_startup.state != STM_STARTUP_READY ||
        !dp_zero(t) || !t->encoder_valid || strcmp(t->state, "DISARMED") || now < t->rx_ms ||
        now - t->rx_ms >= WIFI_CONTROL_TEL_MS ||
        (unsigned)plan.target > DP_RIGHT || (unsigned)plan.mode > DP_SEEK_STEP ||
        !dp_search_valid(plan) || (plan.direction != 1 && plan.direction != -1) ||
        !plan.low || plan.low > plan.high ||
        plan.high > (plan.pair91 == PAIR_FORWARD_12 ? FORWARD_12_PM : 100) ||
        !plan.step || plan.step > 1000 || (plan.high-plan.low) % plan.step) return false;
    uint32_t base;
    if (!wifi_uart_allocate_seq(&base) || base > UINT32_MAX - 4095U) return false;
    for (unsigned i = 1; i <= 4095; ++i) {
        uint32_t n;
        if (!wifi_uart_allocate_seq(&n) || n != base + i) return false;
    }
    dp.plan = plan;
    dp.base = base;
    dp.expected = plan.direction * (dp_down(plan.mode) ? plan.high : plan.low);
    dp.last_tel_at = t->rx_ms;
    dp.last_tel_tick = dp.last_ack_tick = t->t_ms;
    dp.drop = t->drop;
    dp.err = t->err;
    dp.phase = DP_SELECT;
    return true;
}

static const char *dp_type(void)
{
    switch (dp.phase) {
    case DP_SELECT: return "DUTY_LIFTED";
    case DP_ARM: return "ARM";
    case DP_ZERO: return "CMD";
    case DP_START:
        return dp.plan.target==DP_LEFT ? "DUTY_LEFT" :
               dp.plan.target==DP_RIGHT ? "DUTY_RIGHT" : "DUTY_START";
    case DP_KEEP1: case DP_KEEP2: return "DUTY_KEEP";
    case DP_STOP: return "DISARM";
    default: return "";
    }
}

static const char *dp_ack_type(void)
{
    if (dp.phase==DP_START && dp.plan.mode==DP_SEEK)
        return dp.plan.target==DP_LEFT ? "SEEK_LEFT" : "SEEK_RIGHT";
    if (dp.phase==DP_START && dp.plan.mode==DP_SEEK_STEP)
        return dp.plan.target==DP_LEFT ? "SSTEP_LEFT" : "SSTEP_RIGHT";
    return dp_type();
}

static uint32_t dp_seq(void)
{
    /* The final number is reserved for DISARM, including early termination. */
    if (dp.phase>=DP_STOP) return dp.base+4095U;
    if (dp.phase==DP_KEEP1) return dp.base+4U+dp.keeps;
    return dp.base+(unsigned)(dp.phase-DP_SELECT);
}

/* Use local receipt times for deadlines. Compare STM ticks only to STM ticks. */
/* UART reason numbers mirror duty_reason_t on STM32. */
enum { DUTY_PERMISSION=2, DUTY_OUTPUT=6, DUTY_NOT_STILL=7, DUTY_REVERSE=8,
       DUTY_NO_START=9, DUTY_STOPPED=10, DUTY_UNCONFIRMED=11, DUTY_IDLE_MOVED=12,
       DUTY_RX_START=13, DUTY_RX_ATTACH=14, DUTY_RX_UPDATE=15 };

static unsigned count_levels(void)
{
    return 1U + (dp.plan.high-dp.plan.low)/dp.plan.step;
}

/* A malformed abort still stops the run, but cannot assign a motor fault. */
static void accept_abort(const char *line, uint32_t tick)
{
    uint32_t code, sides;
    char expected[112];
    if (dp.phase!=DP_KEEP1 || tick-dp.last_ack_tick>INT32_MAX ||
        !stm_parse_u32_field(line,"code=",&code) ||
        !stm_parse_u32_field(line,"sides=",&sides) ||
        !(((code==DUTY_PERMISSION || code==DUTY_NOT_STILL || code==DUTY_OUTPUT) && sides==0) ||
          (dp.plan.speed_cps && sides==0 &&
           ((code==DUTY_RX_START && dp.points==0U && !dp.corrections) ||
            (code==DUTY_RX_ATTACH && dp.points==1U && !dp.corrections) ||
            (code==DUTY_RX_UPDATE && dp.points==1U))) ||
          ((code==DUTY_REVERSE || code==DUTY_NO_START || code==DUTY_STOPPED ||
            code==DUTY_UNCONFIRMED) && sides>=1 && sides<=3) ||
          (code==DUTY_IDLE_MOVED && ((dp.plan.target==DP_LEFT && sides==2U) ||
                                     (dp.plan.target==DP_RIGHT && sides==1U))))) {
        dp_cancel("invalid_abort");
        return;
    }
    int n=snprintf(expected,sizeof expected,
        "DUTY_ABORT,arm=%" PRIu32 ",seq=%" PRIu32 ",code=%" PRIu32
        ",sides=%" PRIu32 ",t_ms=%" PRIu32,
        dp.base+1U,dp.base+3U+dp.keeps,code,sides,tick);
    if (n<=0 || (size_t)n>=sizeof expected || strcmp(line,expected)) {
        dp_cancel("invalid_abort");
        return;
    }
    dp.sides=sides;
    if (code==DUTY_RX_START) { dp_cancel("rx_start"); return; }
    if (code==DUTY_RX_ATTACH) { dp_cancel("rx_attach"); return; }
    if (code==DUTY_RX_UPDATE) { dp_cancel("rx_update"); return; }
    dp_cancel(code==DUTY_OUTPUT ? "output" : code==DUTY_NOT_STILL ? "not_still" : code==DUTY_PERMISSION ? "model_guard" :
              code==DUTY_NO_START ? "no_start" : code==DUTY_STOPPED ? "stopped" :
              code==DUTY_REVERSE ? "reverse" : code==DUTY_IDLE_MOVED ? "idle_moved" : "motion_unknown");
}

static unsigned count_points(void)
{
    return dp_restarts(dp.plan.mode) ? 2U*count_levels() : count_levels()+1U;
}

static int expected_point(unsigned index)
{
    unsigned i=index-1U;
    if (dp_restarts(dp.plan.mode)) {
        if (i%2U) return 0;
        i/=2U;
    }
    if (i>=count_levels()) return 0;
    const int delta=(int)i*dp.plan.step;
    const int level=dp_down(dp.plan.mode) ? dp.plan.high-delta : dp.plan.low+delta;
    return dp.plan.direction*level;
}

/* First report at 300 ms or later, then at least 100 ms apart, before 5 s. */
enum { SPEED_RUN_MS = 5000, SPEED_MAX_REPORTS = (SPEED_RUN_MS - 300 + 99) / 100 };
enum { FORWARD12_RUN_MS = 5000 };

static uint32_t point_interval(void)
{
    if (!dp.point_value) return 400U;
    if (dp.plan.pair91 == PAIR_FORWARD_12) return FORWARD12_RUN_MS;
    return dp.plan.speed_cps ? SPEED_RUN_MS : 1000U;
}

/* The first preparation has no prior output. Subsequent zeros are different:
 * even with PWM off, counts or CPS may still be changing. */
static uint32_t point_deadline(void)
{
    if (dp.points && !dp.point_value) return 2000U;
    return point_interval();
}

static bool interval_ok(uint32_t tick)
{
    uint32_t origin=dp.points ? dp.point_tick : dp.start_tick;
    if (dp.points && !dp.point_value) {
        if (!dp.quiet || tick-dp.point_tick>=2000U) return false;
        origin=dp.since;
    }
    const uint32_t gap=tick-origin;
    return gap>=point_interval() && gap<=point_interval()+20U;
}

/* A zero point can overtake the last queued TEL. The motor is already
 * commanded off. Do not renew KEEP or accept quiet until that TEL matches. */
static bool awaiting_final_tel(void)
{
    return dp.phase==DP_KEEP1 && dp.plan.speed_cps && dp.points==2U && !dp.witnessed;
}

static void accept_quiet(const char *line, uint32_t tick)
{
    uint32_t since;
    char canonical[112];
    if (dp.phase!=DP_KEEP1 || !dp.points || dp.point_value || dp.quiet || awaiting_final_tel() ||
        !stm_parse_u32_field(line,"since=",&since) ||
        since-dp.point_tick>=1600U || tick-since<200U || tick-since>220U ||
        tick-dp.last_ack_tick>INT32_MAX) {
        dp_cancel("invalid_quiet");
        return;
    }
    int n=snprintf(canonical,sizeof canonical,
        "DUTY_QUIET,arm=%" PRIu32 ",i=%" PRIu32 ",since=%" PRIu32 ",t_ms=%" PRIu32,
        dp.base+1U,dp.points,since,tick);
    if (n<=0 || (size_t)n>=sizeof canonical || strcmp(line,canonical)) {
        dp_cancel("invalid_quiet");
        return;
    }
    dp.quiet=true;
    dp.since=since;
}

/* STM repeats all completed no-start bits at every edge and at the end.
 * Only the preceding nonzero level can add a bit. A continuous track
 * cannot return to the pre-start state once rotation has been proven. */
static bool dp_match_history(const char *suffix, uint64_t mask)
{
    if (!dp_seeking(dp.plan.mode)) return *suffix=='\0';
    char history[24];
    int n=snprintf(history,sizeof history,",m=%08" PRIx32 "%08" PRIx32,
                   (uint32_t)(mask>>32),(uint32_t)mask);
    return n==19 && !strcmp(history,suffix);
}

static bool dp_point_history(const char *suffix)
{
    if (dp_match_history(suffix,dp.misses)) return true;
    if (!dp_seeking(dp.plan.mode) || dp.point_value > -40 || dp.point_value < -100)
        return false;
    uint64_t bit=UINT64_C(1) << (unsigned)(-dp.point_value-40);
    if (dp.plan.mode==DP_SEEK && dp.misses!=bit-1U) return false;
    if (!dp_match_history(suffix,dp.misses|bit)) return false;
    dp.misses|=bit;
    return true;
}

static void accept_point(const char *line, uint32_t tick, uint64_t now)
{
    const unsigned index=dp.points+1;
    if (dp.phase!=DP_KEEP1 || index>count_points() || dp.failure) {
        dp_cancel("unexpected_point");
        return;
    }
    char expected[112];
    int value=expected_point(index);
    int n=snprintf(expected,sizeof expected,
        "DUTY_POINT,arm=%" PRIu32 ",i=%u,value=%d,t_ms=%" PRIu32,
        dp.base+1U,index,value,tick);
    if (n<=0 || (size_t)n>=sizeof expected || strncmp(line,expected,(size_t)n) ||
        !interval_ok(tick) || tick-dp.last_ack_tick>INT32_MAX ||
        !dp_point_history(line+n)) {
        dp_cancel("point_mismatch");
        return;
    }
    if (dp.plan.speed_cps && index==2 && (!dp.corrections ||
        (dp.plan.ctl == MODE114_ROOM && dp.corrected_at - dp.first_pwm < SPEED_RUN_MS - 120U) ||
        (split_floor107(dp.plan.ctl) &&
         right_goal107(dp.plan.ctl, dp.corrections) != split_floor107(dp.plan.ctl)) ||
        (!dp.witnessed && (tick==dp.corrected_at || tick-dp.corrected_at>50U)))) {
        dp_cancel("no_speed_report");
        return;
    }
    if (index == 1U) dp.first_pwm = tick;
    dp.points=index;
    dp.quiet=dp.echoed=false;
    dp.point_tick=tick;
    dp.previous_value=dp.point_value;
    dp.point_value=value;
    dp.point_at=now;
}

/* The final 400 ms at zero still needs a fresh KEEP. Wait until an ACK in
 * that window, then stop issuing KEEP before the terminal message. */
static void keep_due(uint64_t now)
{
    const uint32_t origin=dp.quiet ? dp.since : dp.point_tick;
    if (dp.points==count_points() &&
        dp.quiet && dp.echoed &&
        dp.last_ack_tick-origin<=400U && dp.last_ack_tick-origin>=145U) {
        dp.phase=DP_RESULT;
        return;
    }
    uint64_t since=now-dp.sent_at;
    if (since>=220U || dp.keeps>=4090U) dp_cancel("keep_late");
}

static uint32_t dp_stop_limit(void)
{
    return dp.phase == DP_STOP_TEL && dp.off_seen ? 500U : WIFI_CONTROL_STOP_CONFIRM_MS;
}

static void dp_expire(uint64_t now)
{
    if (!dp_active()) return;
    if (dp.phase >= DP_STOP) {
        if (dp.waiting && now - dp.sent_at >= dp_stop_limit()) {
            dp_cancel("stop_timeout");
            dp.phase = DP_UNCONFIRMED;
        }
        return;
    }
    if (now - dp.last_tel_at >= WIFI_CONTROL_TEL_MS) dp_cancel("stale_tel");
    else if (dp.waiting && now - dp.sent_at >= WIFI_CONTROL_ACK_MS) dp_cancel("ack_timeout");
    else if (awaiting_final_tel() && now-dp.point_at>=50U) dp_cancel("no_speed_report");
    else if (dp.phase == DP_START && !dp.waiting && now-dp.sent_at >= 200U)
        dp_cancel("sample_timeout");
    else if (dp.phase>=DP_KEEP1 && now-(dp.points ? dp.point_at : dp.start_at)
             >=point_deadline()+150U) dp_cancel("point_timeout");
}

static void dp_step(uint64_t now, bool permitted)
{
    dp_expire(now);
    if (!dp_active()) return;
    if (dp.phase < DP_STOP && (!permitted || s_stm_startup.state != STM_STARTUP_READY))
        dp_cancel("permission");
    if (dp.waiting || dp.phase == DP_RESULT || dp.phase == DP_STOP_TEL) return;
    if (dp.phase == DP_START && !dp.sample_ready) return;
    if (dp.phase==DP_KEEP1) {
        if (awaiting_final_tel()) return;
        keep_due(now);
        if (dp.phase==DP_RESULT || (dp.phase==DP_KEEP1 && now-dp.sent_at<120U)) return;

        if (dp.phase==DP_KEEP1 && dp.plan.speed_cps && dp.points==1U &&
            now-dp.last_tel_at>40U) return;
    }

    char line[WIFI_CONTROL_UART_FRAME_SIZE];
    const uint32_t seq = dp_seq(), arm = dp.base + 1U;
    int n;
    switch (dp.phase) {
    case DP_SELECT: case DP_KEEP1: case DP_KEEP2:
        n = snprintf(line, sizeof line, "%s,seq=%" PRIu32 ",arm=%" PRIu32 "\n",
                     dp_type(), seq, arm);
        if (dp.phase==DP_KEEP1 && dp.quiet && !dp.echoed) {
            n=snprintf(line,sizeof line,
                "DUTY_KEEP,seq=%" PRIu32 ",arm=%" PRIu32 ",quiet=%" PRIu32 ",since=%" PRIu32 "\n",
                seq,arm,dp.points,dp.since);
            dp.echoed=true;
        }
        break;
    case DP_ARM:
        n = snprintf(line, sizeof line, "ARM,seq=%" PRIu32 "\n", seq);
        break;
    case DP_ZERO:
        n = snprintf(line, sizeof line, "CMD,seq=%" PRIu32
                     ",vx_mmps=0,w_mradps=0,timeout_ms=300\n", seq);
        break;
    case DP_START: {
        static const char *const modes[] = {"UP", "DOWN", "RESTART", "RDOWN", "SEEK", "SSTEP"};
        n = snprintf(line, sizeof line, "%s,seq=%" PRIu32 ",arm=%" PRIu32
                     ",mode=%s,dir=%c,lo=%u,hi=%u,step=%u\n", dp_type(), seq, arm,
                     modes[dp.plan.mode], dp.plan.direction == 1 ? 'F' : 'R',
                     (unsigned)dp.plan.low, (unsigned)dp.plan.high, (unsigned)dp.plan.step);
        dp.start_at = now;
        break;
    }
    case DP_STOP:
        n = snprintf(line, sizeof line, WIFI_CONTROL_UART_CANCEL "DISARM,seq=%" PRIu32 "\n", seq);
        break;
    default: return;
    }
    if (dp.plan.speed_cps && (dp.phase==DP_SELECT || dp.phase==DP_START ||
        dp.phase==DP_KEEP1 || dp.phase==DP_KEEP2) && n>0 && (size_t)n<sizeof line) {
        char original[sizeof line];
        memcpy(original,line,(size_t)n+1);
        n = snprintf(line,sizeof line,"%c,5,%d,%s",dp.plan.ctl,dp.plan.speed_cps,original);
    }
    if (dp.plan.pair91 && (dp.phase==DP_SELECT || dp.phase==DP_START ||
        dp.phase==DP_KEEP1 || dp.phase==DP_KEEP2) && n>0 && (size_t)n<sizeof line) {
        char body[sizeof line];
        memcpy(body, line, (size_t)n + 1U);
        n = snprintf(line, sizeof line, "B1%s,%s", tracks91(dp.plan.pair91), body);
    }
    dp.sent_at = now;
    dp.waiting = true;
    if (n <= 0 || (size_t)n >= sizeof line || preview_write(STM_UART_PORT, line, n) != n) {
        bool stop_failed = dp.phase == DP_STOP;
        dp_cancel("short_write");
        if (stop_failed) dp.phase = DP_UNCONFIRMED;
    }
}

/* Only a complete, canonical acknowledgment for the one outstanding request
 * can advance the transaction. RESULT also binds the signed first value. */
static bool dp_output_matches(const stm_telemetry_t *, int);
/* State belongs to dp. Reset together with the complete transaction. */
static bool output69(const stm_telemetry_t *t)
{
    if (!dp.corrections) return dp_output_matches(t, dp.point_value);
    /* A response may overtake one queued TEL. Accept only the immediately
     * preceding pair for a timestamp strictly earlier than the new edge. */
    uint32_t age = dp.corrected_at - t->t_ms;
    if (age && age <= 50U)
        return t->left_pwm == dp.previous_left && t->right_pwm == dp.previous_right;
    if (age && age <= INT32_MAX) return false;
    if (t->encoder_t_ms == dp.corrected_at &&
        (t->left_cps != dp.lc || t->right_cps != dp.rc)) return false;
    return t->left_pwm == dp.left && t->right_pwm == dp.right;
}

static bool drive69(const char *line, uint32_t tick)
{
    int32_t lc, rc, lp, rp;
    int dir = dp.plan.direction;
    if (dp.corrections && !dp.witnessed) return false;
    if (dp.phase != DP_KEEP1 || dp.points != 1U || dp.failure ||
        tick - dp.point_tick < 300U || tick - dp.point_tick >= SPEED_RUN_MS ||
        tick - dp.last_ack_tick > INT32_MAX ||
        (dp.corrections && (tick - dp.corrected_at < 100U || tick - dp.corrected_at > 120U)) ||
        !stm_parse_i32_field(line,"lc=",&lc) || !stm_parse_i32_field(line,"rc=",&rc) ||
        !stm_parse_i32_field(line,"lp=",&lp) || !stm_parse_i32_field(line,"rp=",&rp) ||
        (dir > 0 ? (lc <= 0 || rc <= 0 || lp <= 0 || rp <= 0)
                 : (lc >= 0 || rc >= 0 || lp >= 0 || rp >= 0)) ||
        lp < -100 || lp > 100 || rp < -100 || rp > 100) return false;
    char canonical[128];
    int n;
    room_row_t row = {0};
    if (dp.plan.ctl == MODE114_ROOM) {
        const uint32_t ms = tick - dp.first_pwm;
        uint32_t applied;
        if (ms >= SPEED_RUN_MS || dp.corrections >= SPEED_MAX_REPORTS ||
            dp.corrections >= sizeof dp.rows / sizeof dp.rows[0] ||
            !stm_parse_u32_field(line, "at=", &applied) ||
            applied - tick > 20U || applied - dp.first_pwm >= SPEED_RUN_MS) return false;
        const room_goal_t g = room114(ms);
        n = snprintf(canonical, sizeof canonical,
            "DRIVE,arm=%" PRIu32 ",lc=%" PRIi32 ",rc=%" PRIi32 ",lp=%" PRIi32
            ",rp=%" PRIi32 ",id=%u,lg=%u,rg=%u,at=%" PRIu32 ",t_ms=%" PRIu32,
            dp.base+1U, lc, rc, lp, rp, (unsigned)g.id, (unsigned)g.left,
            (unsigned)g.right, applied, tick);
        row = (room_row_t){lc, rc, (uint16_t)ms, (uint16_t)(applied-dp.first_pwm),
                           g.left, g.right, (uint8_t)g.id, (uint8_t)lp, (uint8_t)rp};
    } else if (split_floor107(dp.plan.ctl)) {
        n = snprintf(canonical, sizeof canonical,
            "DRIVE,arm=%" PRIu32 ",lc=%" PRIi32 ",rc=%" PRIi32 ",lp=%" PRIi32
            ",rp=%" PRIi32 ",rg=%d,t_ms=%" PRIu32, dp.base+1U, lc, rc, lp, rp,
            right_goal107(dp.plan.ctl, dp.corrections + 1U), tick);
    } else {
        n = snprintf(canonical, sizeof canonical,
            "DRIVE,arm=%" PRIu32 ",lc=%" PRIi32 ",rc=%" PRIi32 ",lp=%" PRIi32
            ",rp=%" PRIi32 ",t_ms=%" PRIu32, dp.base+1U, lc, rc, lp, rp, tick);
    }
    if (n <= 0 || (size_t)n >= sizeof canonical || strcmp(line, canonical)) return false;
    if (dp.plan.ctl == MODE114_ROOM) {
        dp.rows[dp.corrections] = row;
        if (row.source == 169U) dp.saw230 = true;
    }
    dp.previous_left = dp.corrections ? dp.left : dp.point_value;
    dp.previous_right = dp.corrections ? dp.right : dp.point_value;
    dp.lc = lc;
    dp.rc = rc;
    dp.left = lp;
    dp.right = rp;
    dp.corrected_at = tick;
    dp.witnessed = false;
    /* Count accepted DRIVE reports once, regardless of browser refresh rate. */
    if (dp.plan.speed_cps == 500) {
        if (lp == 100) ++dp.cap_left;
        if (rp == 100) ++dp.cap_right;
    }
    ++dp.corrections;
    return true;
}

/* Keep the original ARM, zero CMD and DISARM acknowledgments unwrapped.
 * Other P replies echo the signed goal and the number of committed updates.
 * A missing final DRIVE is detectable even when the next frame is zero. */
static const char *unwrap69(const char *line)
{
    int cps = 0;
    char mode;
    const char *p = prefix69(line, &cps, &mode);
    if (!p) return NULL;
    if (!dp.plan.speed_cps) return cps ? NULL : line;
    if (!cps) {
        if ((dp.phase == DP_ARM || dp.phase == DP_ZERO || dp.phase == DP_STOP) &&
            !strncmp(line, "ACK,", 4)) return line;
        return NULL;
    }
    if (mode != dp.plan.ctl || cps != dp.plan.speed_cps || dp.phase == DP_ARM || dp.phase == DP_ZERO ||
        dp.phase >= DP_STOP || p[0] < '0' || p[0] > '9') return NULL;
    unsigned count = (unsigned)(p[0]-'0');
    ++p;
    if (*p >= '0' && *p <= '9') {
        if (!count) return NULL;
        count = 10U * count + (unsigned)(*p - '0');
        ++p;
    }
    if (*p != ',' || count > SPEED_MAX_REPORTS) return NULL;
    ++p;
    if (count != dp.corrections + (!strncmp(p,"DRIVE,",6) ? 1U : 0U)) return NULL;
    return p;
}
static void dp_reply(const char *line, uint64_t now)
{
    dp_expire(now);
    if (!dp_active()) return;
    char canonical[WIFI_CONTROL_UART_FRAME_SIZE];
    uint32_t tick;
    if ((dp.plan.speed_cps || dp.plan.pair91) && !strncmp(line,"ERR,",4)) {
        dp_cancel("stm_rejected");
        return;
    }
    if (dp.plan.pair91 && dp.phase != DP_ARM && dp.phase != DP_ZERO &&
        dp.phase < DP_STOP) {
        if (strncmp(line, "B1", 2) || parse91(line + 2) != dp.plan.pair91 || line[4] != ',') {
            dp_cancel("pair_mismatch");
            return;
        }
        line += 5;
    }
    line = unwrap69(line);
    if (!line) {
        dp_cancel("speed_tag");
        return;
    }
    if (!stm_parse_u32_field(line, "t_ms=", &tick)) {
        dp_cancel("bad_tick");
        return;
    }
    if (dp.plan.speed_cps && !strncmp(line,"DRIVE,",6)) {
        if (!drive69(line,tick)) dp_cancel("speed_report");
        return;
    }
    if (!strncmp(line,"DUTY_ABORT,",11)) {
        accept_abort(line,tick);
        return;
    }
    if (!strncmp(line,"DUTY_QUIET,",11)) {
        accept_quiet(line,tick);
        return;
    }
    if (!strncmp(line,"DUTY_POINT,",11)) {
        accept_point(line,tick,now);
        return;
    }
    if (dp.phase == DP_RESULT) {
        int n = snprintf(canonical, sizeof canonical,
            "DUTY_RESULT,arm=%" PRIu32 ",seq=%" PRIu32 ",proposed=%d,t_ms=%" PRIu32,
            dp.base+1U, dp.base+3U+dp.keeps, dp.expected, tick);
        if (n <= 0 || (size_t)n >= sizeof canonical || strncmp(canonical,line,(size_t)n) ||
            !dp_match_history(line+n,dp.misses) || now - dp.start_at < 400U ||
            dp.points!=count_points() || dp.point_value!=0 ||
            !interval_ok(tick) ||
            tick - dp.last_ack_tick > INT32_MAX) {
            dp_cancel("result_mismatch");
            return;
        }
        dp.last_ack_tick = tick;
        if (dp_seeking(dp.plan.mode) && dp.misses==(UINT64_C(1)<<61)-1U) {
            dp.sides=(unsigned)dp.plan.target;
            dp_cancel("no_start"); // All 61 levels observed, no confirmed rotation.
            return;
        }
        dp.calculated = true;
        dp.phase = DP_STOP;
        return;
    }
    int n = snprintf(canonical, sizeof canonical, "ACK,seq=%" PRIu32 ",type=%s,t_ms=%" PRIu32,
                     dp_seq(), dp_ack_type(), tick);
    if (dp.phase == DP_STOP_TEL || !dp.waiting || n <= 0 || (size_t)n >= sizeof canonical ||
        strcmp(canonical, line) || tick - dp.last_ack_tick > INT32_MAX) {
        dp_cancel("ack_mismatch");
        return;
    }
    dp.last_ack_tick = tick;
    if (dp.phase == DP_ARM) dp.arm_tick = tick;
    if (dp.phase == DP_START) dp.start_tick = tick;
    if (dp.phase == DP_STOP) {
        dp.phase = DP_STOP_TEL; /* Keep the original deadline from the stop write. */
    } else {
        if (dp.phase==DP_KEEP1) ++dp.keeps;
        else dp.phase = (dp_phase_t)(dp.phase + 1);
        dp.waiting = false;
    }
}

static bool dp_output_matches(const stm_telemetry_t *t, int level)
{
    switch (dp.plan.target) {
    case DP_LEFT: return t->left_pwm==level && !t->right_pwm && !t->right_cps;
    case DP_RIGHT: return t->right_pwm==level && !t->left_pwm && !t->left_cps;
    case DP_BOTH: return t->left_pwm == level &&
                         t->right_pwm == (opposite91(dp.plan.pair91) ? -level : level);
    default: return false;
    }
}

/* Lifted bench only. A matching DISARM ACK and a fresh zero-output TEL
 * must arrive within the original limit before pair verification can extend it. */
static void dp_tel(const stm_telemetry_t *t, uint64_t now)
{
    dp_expire(now);
    if (!dp_active()) return;
    /* Any rejected TEL breaks the pair, including the early returns below. */
    const bool previous_zero = dp.have_zero;
    dp.have_zero = false;
    uint32_t elapsed = t->t_ms - dp.last_tel_tick;
    /* A queued TEL can predate a point. Use its STM time to distinguish
     * that one old sample from an unexpected motor output. */
    int expected=0;
    if (dp.phase==DP_KEEP1 || dp.phase==DP_RESULT) {
        expected=dp.point_value;
        if (dp.points && t->t_ms-dp.point_tick>INT32_MAX &&
            dp.point_tick-t->t_ms<=50U) expected=dp.previous_value;
    }
    bool stopping=dp.phase==DP_STOP || dp.phase==DP_STOP_TEL;
    const bool final_tel=awaiting_final_tel();
    if (final_tel && (t->encoder_t_ms!=dp.corrected_at || t->t_ms==dp.point_tick ||
                      dp.point_tick-t->t_ms>50U)) {
        dp_cancel("no_speed_report");
        return;
    }
    bool matches=dp_output_matches(t,expected);
    if (dp.plan.speed_cps && dp.corrections && dp.points==1U && !stopping)
        matches = output69(t);
    if (dp.plan.speed_cps && dp.corrections && dp.points==2U &&
        dp.point_tick-t->t_ms<=50U && dp.point_tick!=t->t_ms && !stopping)
        matches = output69(t);
    if (stopping && !strcmp(t->state,"ARMED") && dp.phase==DP_STOP)
        matches=matches || dp_output_matches(t,dp.point_value);
    if (!elapsed || elapsed>INT32_MAX || !t->valid || t->vx_mmps || t->w_mradps ||
        !matches || (dp.phase<=DP_START && !dp_zero(t))) {
        dp_cancel("bad_tel");
        return;
    }
    /* ARM invalidates the preceding sample. That one transient TEL cannot
     * authorize START, refresh freshness, or mask nonzero output or a fault. */
    if (!t->encoder_valid) {
        if (dp.phase == DP_ZERO && t->t_ms - dp.arm_tick < 5U &&
            !strcmp(t->state,"ARMED") && t->last_seq == dp.base+1U &&
            !t->encoder_arm_valid && !t->encoder_arm_seq &&
            t->drop == dp.drop && t->err == dp.err) return;
        dp_cancel("invalid_encoder");
        return;
    }
    if (dp.plan.speed_cps && dp.corrections && (dp.points==1U || final_tel) &&
        !stopping && t->encoder_t_ms==dp.corrected_at) dp.witnessed=true;
    dp.last_tel_tick = t->t_ms;
    dp.last_tel_at = now;
    if (t->drop != dp.drop || t->err != dp.err) {
        dp_cancel("uart_error");
        if (dp.phase == DP_STOP_TEL) {
            /* Reject this report. Later clean reports can only prove an abort. */
            dp.drop = t->drop;
            dp.err = t->err;
            return;
        }
    }
    if (!strcmp(t->state, "FAULT")) dp_cancel("fault");
    if (dp.phase >= DP_START && dp.phase < DP_STOP) {
        const uint32_t age = t->encoder_t_ms - dp.arm_tick;
        if (dp.phase == DP_RESULT && !strcmp(t->state,"DISARMED")) {
            dp_cancel("no_result");
        } else if (strcmp(t->state,"ARMED") || !t->encoder_arm_valid ||
            t->encoder_arm_seq != dp.base+1U || t->t_ms-t->encoder_t_ms > 20U ||
            !age || age > INT32_MAX) {
            dp_cancel("arm_sample");
        } else if (dp.phase == DP_START && !dp.waiting &&
                   t->last_seq == dp.base+2U && t->t_ms-dp.last_ack_tick < 200U) {
            dp.sample_ready = true;
        }
    }
    if (dp.phase != DP_STOP_TEL) return;
    const uint32_t limit = dp_stop_limit();
    if (strcmp(t->state, "DISARMED") || strcmp(t->reason, "DISARM") ||
        t->last_seq != dp.base + 4095U || t->left_pwm || t->right_pwm ||
        t->t_ms - dp.last_ack_tick >= limit || t->t_ms - t->encoder_t_ms > 20U ||
        t->encoder_t_ms - dp.last_ack_tick >= limit ||
        now < t->rx_ms || now - t->rx_ms >= WIFI_CONTROL_TEL_MS) return;

    dp.off_seen = true;
    if (!dp_zero(t)) return;
    if (previous_zero && now > dp.zero_at && t->t_ms - dp.zero_tick == 100U &&
        t->left_count == dp.zero_left && t->right_count == dp.zero_right) {
        dp.phase = dp.calculated && !dp.failure ? DP_PASS : DP_ABORTED;
        return;
    }
    dp.have_zero = true;
    dp.zero_tick = t->t_ms;
    dp.zero_at = now;
    dp.zero_left = t->left_count;
    dp.zero_right = t->right_count;
}

/* Lifted bench /ws. Session, lease and tickets use
 * s_stm_lock. The HTTP task reads a publication, never UART task state. */
typedef enum { PV_SELECT, PV_HOLD, PV_RELEASE } pv_op_t;
typedef struct {
    pv_op_t op;
    uint32_t boot, session, request, ticket, selection;
    dp_plan_t plan;
} pv_message_t;

static struct {
    dp_phase_t phase;
    int proposed;
    unsigned index, sides, corrections;
    unsigned cap_left, cap_right;
    uint64_t misses;
    int level;
    const char *reason;
} pv_public;

/* Called at the end of a UART decision with s_stm_lock already held. */
static void pv_publish_locked(void)
{
    pv_public.phase = dp.phase;
    pv_public.index=dp.points;
    pv_public.corrections=dp.corrections;
    pv_public.cap_left=dp.cap_left;
    pv_public.cap_right=dp.cap_right;
    pv_public.misses=dp.misses;
    pv_public.sides=dp.sides;
    pv_public.level=dp.point_value;
    pv_public.proposed = dp.phase == DP_PASS ? dp.expected : 0;
    pv_public.reason = dp.failure;
}

static bool pv_take(const char **p, const char *literal)
{
    size_t n = strlen(literal);
    if (strncmp(*p, literal, n)) return false;
    *p += n;
    return true;
}

static bool pv_number(const char **p, const char *name, uint32_t *v)
{
    if (!pv_take(p, name) || (**p == '0' && (*p)[1] >= '0' && (*p)[1] <= '9')) return false;
    return wifi_command_parse_u32(p, v);
}

static bool pv_parse(const uint8_t *data, size_t n, pv_message_t *out)
{
    if (!data || !out || !n || n > WIFI_COMMAND_MAX_FRAME_SIZE) return false;
    for (size_t i=0; i<n; ++i)
        if (data[i] < 0x21 || data[i] > 0x7e) return false;
    char text[WIFI_COMMAND_MAX_FRAME_SIZE+1];
    memcpy(text,data,n);
    text[n]=0;
    const char *p=text;
    pv_message_t msg={0};
    /* A cached one-second page must not start a five-second run. */
    bool speed = pv_take(&p,"BV,SPEED5");
    bool pair = !speed && pv_take(&p,"BV,PAIR1");
    if (pair || speed || pv_take(&p,"BV,SELECT")) msg.op=PV_SELECT;
    else if (pv_take(&p,"BV,LEFT")) {msg.op=PV_SELECT; msg.plan.target=DP_LEFT;}
    else if (pv_take(&p,"BV,RIGHT")) {msg.op=PV_SELECT; msg.plan.target=DP_RIGHT;}
    else if (pv_take(&p,"BV,HOLD")) msg.op=PV_HOLD;
    else if (pv_take(&p,"BV,RELEASE")) msg.op=PV_RELEASE;
    else return false;
    if (!pv_number(&p,",b=",&msg.boot) || !pv_number(&p,",s=",&msg.session) ||
        !pv_number(&p,",q=",&msg.request) || !msg.request || !msg.session) return false;
    if (msg.op != PV_RELEASE && (!pv_number(&p,",k=",&msg.ticket) || !msg.ticket)) return false;
    if (pair) {
        if (!pv_take(&p,",tracks=")) return false;
        unsigned id = parse91(p);
        if (!id) return false;
        p += 2;
        const uint16_t level = pair_level96(id);
        msg.plan = (dp_plan_t){.mode=DP_DOWN, .direction=left91(id), .pair91=id,
                              .target=DP_BOTH, .low=level, .high=level, .step=1U};
    } else if (speed) {
        int dir;
        uint32_t goal, start;
        if (pv_take(&p,",d=F")) dir=1;
        else if (pv_take(&p,",d=R")) dir=-1;
        else return false;
        if (!pv_number(&p,",cps=",&goal) || (goal>320U && goal!=500U)) return false;
        if (!pv_number(&p,",start=",&start) || start>100U) return false;
        msg.plan=(dp_plan_t){.mode=DP_DOWN, .direction=dir,
                             .low=(uint16_t)start, .high=(uint16_t)start, .step=1,
                             .target=DP_BOTH, .speed_cps=dir*(int)goal};
        if (pv_take(&p,",ctl=OFF")) msg.plan.ctl=MODE70_OFF;
        else if (pv_take(&p,",ctl=PI_PAIR")) msg.plan.ctl=MODE104_SPLIT;
        else if (pv_take(&p,",ctl=PI_R280")) msg.plan.ctl=MODE107_R280;
        else if (pv_take(&p,",ctl=PI_R230")) msg.plan.ctl=MODE107_R230;
        else if (pv_take(&p,",ctl=PI_ROOM")) msg.plan.ctl=MODE114_ROOM;
        else if (pv_take(&p,",ctl=PI")) msg.plan.ctl=MODE70_PI;
        else if (pv_take(&p,",ctl=P")) msg.plan.ctl=MODE70_P;
        else return false;
        if (!goal || !dp_search_valid(msg.plan)) return false;
    } else if (msg.op == PV_SELECT) {
        if (pv_take(&p,",m=UP")) msg.plan.mode=DP_UP;
        else if (pv_take(&p,",m=DOWN")) msg.plan.mode=DP_DOWN;
        else if (pv_take(&p,",m=RDOWN")) msg.plan.mode=DP_RESTART_DOWN;
        else if (pv_take(&p,",m=RESTART")) msg.plan.mode=DP_RESTART;
        else if (pv_take(&p,",m=SEEK")) msg.plan.mode=DP_SEEK;
        else if (pv_take(&p,",m=SSTEP")) msg.plan.mode=DP_SEEK_STEP;
        else return false;
        if (pv_take(&p,",d=F")) msg.plan.direction=1;
        else if (pv_take(&p,",d=R")) msg.plan.direction=-1;
        else return false;
        uint32_t lo,hi,step;
        if (!pv_number(&p,",lo=",&lo) || !pv_number(&p,",hi=",&hi) ||
            !pv_number(&p,",step=",&step) || !lo || lo>hi || hi>100 ||
            !step || step>1000 || (hi-lo)%step) return false;
        msg.plan.low=(uint16_t)lo;
        msg.plan.high=(uint16_t)hi;
        msg.plan.step=(uint16_t)step;
        if (!dp_search_valid(msg.plan)) return false;
    } else if (!pv_number(&p,",sel=",&msg.selection) || !msg.selection) return false;
    if (msg.op == PV_HOLD && pv_take(&p,",tracks=")) {
        msg.plan.pair91 = parse91(p);
        if (!msg.plan.pair91) return false;
        p += 2;
    }
    if (*p) return false;
    *out=msg;
    return true;
}

/* A new offer every 50 ms. Permit an in-flight response to a recent offer.
 * Consuming an offer also retires all older offers for the same session.
 * These numbers limit replay and queue age. They are not authentication. */
typedef struct {
    uint32_t id, session, selection;
    uint64_t issued;
} pv_offer_t;
static pv_offer_t pv_offers[WS_MAX_CLIENTS][3];
static uint32_t pv_next;

static uint32_t pv_issue_locked(size_t slot, uint32_t session, uint32_t selection, uint64_t now)
{
    if (pv_next == UINT32_MAX) return 0;
    pv_offer_t *offers=pv_offers[slot];
    memmove(offers+1,offers,2*sizeof(*offers));
    offers[0]=(pv_offer_t){++pv_next,session,selection,now};
    return pv_next;
}

static bool pv_take_ticket_locked(wifi_ws_session_t *s, const pv_message_t *m)
{
    const uint64_t now=wifi_control_now();
    for (size_t slot=0; slot<WS_MAX_CLIENTS; ++slot) {
        if (s_sessions[slot] != s) continue;
        pv_offer_t *offers=pv_offers[slot];
        for (size_t i=0; i<3; ++i) {
            const pv_offer_t t=offers[i];
            if (t.id != m->ticket || t.session != s->id || t.selection != m->selection) continue;
            if (now<t.issued || now-t.issued>=WIFI_CONTROL_TICKET_VALID_MS) return false;
            memset(offers+i,0,(3-i)*sizeof(*offers));
            return true;
        }
    }
    return false;
}

static bool pv_admit_locked(wifi_ws_session_t *s, const pv_message_t *m)
{
    if (m->op==PV_RELEASE)
        return preview_release_locked(s,m->boot,m->session,m->selection,m->request);
    if (!preview_session_locked(s,m->boot,m->session,m->request) ||
        !pv_take_ticket_locked(s,m)) return false;
     if (m->op==PV_SELECT)
        return preview_select_locked(s,m->boot,m->session,m->request,m->plan);
    if (m->plan.pair91 != preview_owner.plan.pair91) return false;
    return preview_hold_locked(s,m->boot,m->session,m->selection,m->request);
}

static esp_err_t pv_receive(httpd_req_t *req, wifi_ws_session_t *s, const uint8_t *data, size_t n)
{
    pv_message_t m={0};
    const bool parsed=pv_parse(data,n,&m);
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    /* An in-flight HOLD or RELEASE may reach a finished trial.
     * Report that ordering separately. Never grant it or refresh the lease. */
    const bool late=parsed && preview_owner.finished && !preview_owner.live &&
        (pv_public.phase==DP_PASS || pv_public.phase==DP_ABORTED) &&
        (m.op==PV_HOLD || m.op==PV_RELEASE) &&
        m.session==preview_owner.session && m.selection==preview_owner.selection &&
        m.boot==preview_owner.boot && preview_session_locked(s,m.boot,m.session,m.request) &&
        m.request==s->last_request_id+1U && (m.op==PV_RELEASE || pv_take_ticket_locked(s,&m));
    const uint32_t passed=late && pv_public.phase==DP_PASS ? m.selection : 0U;
    const uint32_t aborted=late && pv_public.phase==DP_ABORTED ? m.selection : 0U;
    const bool accepted=parsed && !late && pv_admit_locked(s,&m);
    if (!accepted) preview_closed_locked(s->id);
    xSemaphoreGive(s_stm_lock);
    char buf[192];
    const int len=snprintf(buf,sizeof buf,
        "{\"kind\":\"pv_ack\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"q\":%" PRIu32 ",\"accepted\":%s,\"finished_sel\":%" PRIu32
        ",\"aborted_sel\":%" PRIu32 "}",
        s_boot_id,s->id,m.request,accepted?"true":"false",passed,aborted);
    esp_err_t status=ESP_FAIL;
    if (len>0 && (size_t)len<sizeof buf) {
        httpd_ws_frame_t frame={.type=HTTPD_WS_TYPE_TEXT,.payload=(uint8_t *)buf,.len=(size_t)len};
        status=httpd_ws_send_frame(req,&frame);
    }
    if (status!=ESP_OK) wifi_control_closed(s->id);
    return status;
}

/* SENSOR-LINK 62. Observer only, under s_stm_lock. The existing hook
 * names are retained. TR_ZERO now means a completed pair in t62. */
enum {
    TR_ARM = 1, TR_REPORT = 2, TR_INVALID = 4, TR_SKIPPED = 8,
    TR_WRITE = 16, TR_ACK = 32, TR_OFF = 64, TR_ZERO = 128,
    TR_DECIDED = 256, TR_LEFT_SAME = 512, TR_RIGHT_SAME = 1024,
    TR_PHASE_SHIFT = 12, TR_PHASE_MASK = 0xf000
};
_Static_assert(DP_ARM == 2 && DP_ZERO == 3 && DP_START == 4, "t62 phase codes");

typedef struct {
    uint32_t flags, seq, arm_stm, arm_esp, tel_stm, enc_stm, tel_esp;
    uint32_t write_esp, ack_stm, ack_esp, off_stm, off_esp;
    uint32_t pair_stm, zero_esp, end_esp;
} trace58_t;
static trace58_t pv_trace;

static int trace58_append(const trace58_t *r, char *dst, size_t size, int len)
{
    /* 4 flag digits + fourteen 32-bit words. Keep the original JSON on overflow. */
    enum { EXTRA = 125 };
    if (!r->seq || !(r->flags & TR_DECIDED) || len <= 0 ||
        (size_t)len >= size || size - (size_t)len <= EXTRA || dst[len-1] != '}') {
        return len;
    }
    int n = snprintf(dst + len - 1, size - (size_t)len + 1,
        ",\"t62\":\"%04" PRIx32
        "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32
        "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32
        "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "\"}",
        r->flags, r->seq, r->arm_stm, r->arm_esp, r->tel_stm, r->enc_stm, r->tel_esp,
        r->write_esp, r->ack_stm, r->ack_esp, r->off_stm, r->off_esp,
        r->pair_stm, r->zero_esp, r->end_esp);
    if (n == EXTRA + 1) return len + EXTRA;
    dst[len-1] = '}';
    dst[len] = 0;
    return len;
}

/* A queued selection can be revoked before UART sees it, with no stop sent.
 * Keep that outcome separate from an acknowledged stop. */
static int pv_snapshot(wifi_ws_session_t *s, char *dst, size_t size)
{
    xSemaphoreTake(s_stm_lock,portMAX_DELAY);
    const uint64_t now=wifi_control_now();
    const stm_telemetry_t *t=&s_stm_telemetry;
    const bool fresh=t->valid && now>=t->rx_ms && now-t->rx_ms<WIFI_CONTROL_TEL_MS;
    const bool ready=fresh && t->encoder_valid && dp_zero(t) && !strcmp(t->state,"DISARMED");
    const char *phase="WAIT";
    uint32_t ticket=0;
    if (preview_owner.finished) {
        phase=pv_public.phase==DP_PASS ? "PASS" :
              pv_public.phase==DP_ABORTED ? "ABORTED" : "UNCONFIRMED";
    } else if (preview_owner.used) {
        phase=pv_public.phase==DP_IDLE && !preview_owner.live &&
              !preview_owner.stop_requested ? "CANCELLED" :
              (!preview_owner.live || pv_public.phase>=DP_STOP ? "STOPPING" : "RUNNING");
    } else if (ready && wifi_control_ready_locked()) phase="READY";

    for (size_t i=0; i<WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i]!=s || s->id<=preview_owner.invalid_through ||
            s->id==preview_owner.closed[i]) continue;
        if (!strcmp(phase,"READY") || (preview_owner.live && preview_owner.session==s->id))
            ticket=pv_issue_locked(i,s->id,preview_owner.selection,now);
        break;
    }
    const char *reason=pv_public.reason ? pv_public.reason :
                       preview_owner.loss ? preview_owner.loss : "";
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
        ",\"target\":%u,\"phase\":\"%s\",\"proposed\":%d,\"index\":%u,\"level\":%d,\"miss\":\"%08" PRIx32 "%08" PRIx32 "\",\"sides\":%u,\"reason\":\"%s\",\"fresh\":%s,"
        "\"left\":%" PRIi32 ",\"right\":%" PRIi32 ",\"lc\":%" PRIi32 ",\"rc\":%" PRIi32 "}",
        s_boot_id,s->id,preview_owner.session,preview_owner.selection,ticket,(unsigned)preview_owner.plan.target,phase,
        pv_public.proposed,pv_public.index,pv_public.level,
        (uint32_t)(pv_public.misses>>32),(uint32_t)pv_public.misses,pv_public.sides,reason,fresh?"true":"false",
        t->left_pwm,t->right_pwm,t->left_cps,t->right_cps);
    if (preview_owner.plan.pair91 && len>0 && (size_t)len<size) {
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"tracks\":\"%s\"}",tracks91(preview_owner.plan.pair91));
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
    if (preview_owner.plan.speed_cps && len>0 && (size_t)len<size) {
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"goal\":%d,\"updates\":%u,\"ctl\":\"%s\"}",preview_owner.plan.speed_cps,
            pv_public.corrections,name70(preview_owner.plan.ctl));
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
    if (preview_owner.plan.ctl == MODE114_ROOM && len>0 && (size_t)len<size) {
        unsigned count = pv_public.corrections;
        if (count > SPEED_MAX_REPORTS) len = -1;
        else {
            room_row_t r = count ? dp.rows[count-1U] : (room_row_t){.left=500, .right=500};
            int more=snprintf(dst+len-1,size-(size_t)len+1,
                ",\"path\":[%u,%u,%u,%u,%u]}", (unsigned)r.ms, (unsigned)r.source,
                (unsigned)r.left, (unsigned)r.right, (unsigned)dp.saw230);
            if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
            else len+=more-1;
        }
    }
    if (split_floor107(preview_owner.plan.ctl) && len>0 && (size_t)len<size) {
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"goalR\":%d}", right_goal107(preview_owner.plan.ctl, pv_public.corrections));
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
    if (preview_owner.plan.speed_cps == 500 && len>0 && (size_t)len<size) {
        int more=snprintf(dst+len-1,size-(size_t)len+1,
            ",\"capL\":%u,\"capR\":%u}",pv_public.cap_left,pv_public.cap_right);
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
        else len+=more-1;
    }
    /* Copy only a completed trial for a non-owner. Format after unlocking. */
    const bool include = preview_owner.finished && s->id != preview_owner.session &&
                         (pv_trace.flags & TR_DECIDED);
    trace58_t snapshot;
    if (include) snapshot = pv_trace;
    xSemaphoreGive(s_stm_lock);
    if (include) len = trace58_append(&snapshot, dst, size, len);
    return len>0 && (size_t)len<size ? len : -1;
}

/* Called only by stm_uart_rx_task. Recheck the owner's lease at the last
 * possible point before committing each non-stop frame. No lock spans I/O. */
static int preview_write(int port, const char *line, int n)
{
    if (dp.phase != DP_STOP) {
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
        const bool commit = preview_permitted_locked(wifi_control_now());
        if (!commit) dp.failure = preview_owner.loss;
        xSemaphoreGive(s_stm_lock);
        if (!commit) return -1;
    }
    return uart_write_bytes(port, line, n);
}

static bool preview_check_locked(void)
{
    const bool permitted = preview_permitted_locked(wifi_control_now());
    if (!permitted && dp_active()) dp_cancel(preview_owner.loss ? preview_owner.loss : "permission");
    return permitted;
}

/* Validation of the last stopped TEL and final publication have one lock
 * boundary. A revoked lease cannot turn into PASS during stop confirmation. */
static void preview_finish_locked(void)
{
    pv_publish_locked();
    if (dp.phase < DP_PASS || preview_owner.finished) return;
    preview_owner.live = false;
    preview_owner.pending = false;
    preview_owner.finished = true;
}

/* Observe existing decisions, including zero reports received after expiry.
 * Never refresh an input, grant a request or change a previous verdict. */
static void trace58_after_locked(dp_phase_t before, const stm_telemetry_t *tel, uint64_t now)
{
    trace58_t *r = &pv_trace;
    if (!r->seq) return;
    if (before == DP_ARM && dp.phase == DP_ZERO) {
        r->flags |= TR_ARM;
        r->arm_stm = dp.arm_tick;
        r->arm_esp = (uint32_t)now;
    }
    if (tel && before >= DP_ARM && before <= DP_START &&
        !strcmp(tel->state, "ARMED") && (!(r->flags & TR_REPORT) || !tel->encoder_valid)) {
        /* Prefer an invalid start-up sample over an earlier valid one. */
        r->flags &= ~(TR_PHASE_MASK | TR_SKIPPED);
        r->flags |= TR_REPORT | ((uint32_t)before << TR_PHASE_SHIFT);
        if (!tel->encoder_valid) {
            r->flags |= TR_INVALID;
            if (before == DP_ZERO && dp.phase == DP_ZERO) r->flags |= TR_SKIPPED;
        }
        r->tel_stm = tel->t_ms;
        r->enc_stm = tel->encoder_t_ms;
        r->tel_esp = (uint32_t)now;
    }
    if (!(r->flags & TR_WRITE) && dp.waiting &&
        (dp.phase == DP_STOP || dp.phase == DP_UNCONFIRMED)) {
        r->flags |= TR_WRITE;
        r->write_esp = (uint32_t)dp.sent_at;
    }
    if (before == DP_STOP && dp.phase == DP_STOP_TEL) {
        r->flags |= TR_ACK;
        r->ack_stm = dp.last_ack_tick;
        r->ack_esp = (uint32_t)now;
    }
    if (r->flags & TR_DECIDED) return;
    if (tel && before == DP_STOP_TEL && dp.off_seen && !(r->flags & TR_OFF)) {
        r->flags |= TR_OFF;
        r->off_stm = tel->t_ms;
        r->off_esp = (uint32_t)now;
    }
    if (dp.phase < DP_PASS) return;
    r->flags |= TR_DECIDED;
    r->end_esp = (uint32_t)now;
    if (!tel || before != DP_STOP_TEL ||
        (dp.phase != DP_PASS && dp.phase != DP_ABORTED)) return;

    /* Both STM times are offsets from the DISARM ACK, each under 500 ms.
     * end_esp is also the processing time of the second zero report. */
    r->flags |= TR_ZERO;
    if (dp.zero_left == tel->left_count) r->flags |= TR_LEFT_SAME;
    if (dp.zero_right == tel->right_count) r->flags |= TR_RIGHT_SAME;
    r->pair_stm = ((dp.zero_tick - r->ack_stm) << 16) | (tel->t_ms - r->ack_stm);
    r->zero_esp = (uint32_t)dp.zero_at;
}

static void preview_tel_locked(const stm_telemetry_t *tel)
{
    preview_check_locked();
    const dp_phase_t before = dp.phase;
    const uint64_t now = wifi_control_now();
    dp_tel(tel, now);
    trace58_after_locked(before, tel, now);
    preview_finish_locked();
}

static void preview_reply(const char *line)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    preview_check_locked();
    const dp_phase_t before = dp.phase;
    const uint64_t now = wifi_control_now();
    dp_reply(line, now);
    trace58_after_locked(before, NULL, now);
    preview_finish_locked();
    xSemaphoreGive(s_stm_lock);
}

/* DISARM can arrive before SELECT has been transmitted. Send just the stop,
 * without selecting, arming, or claiming that STM has acknowledged it. */
static void preview_stop_only(void)
{
    uint32_t seq;
    dp.failure = "manual_stop";
    if (!wifi_uart_allocate_seq(&seq)) {
        dp.phase = DP_UNCONFIRMED;
        return;
    }
    dp.base = seq - 4095U;
    dp.last_ack_tick = dp.last_tel_tick = s_stm_telemetry.t_ms;
    dp.drop = s_stm_telemetry.drop;
    dp.err = s_stm_telemetry.err;
    dp.phase = DP_STOP;
}

static void preview_step(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    /* Reopening the page clears only a fully confirmed, retired session.
     * It never selects a plan or sends ARM. Old tickets cannot transfer. */
    if (preview_owner.finished && preview_owner.retired &&
        (dp.phase==DP_PASS || dp.phase==DP_ABORTED) && dp_zero(&s_stm_telemetry) &&
        !strcmp(s_stm_telemetry.state,"DISARMED") && s_stm_telemetry.encoder_valid &&
        wifi_control_now()-s_stm_telemetry.rx_ms<WIFI_CONTROL_TEL_MS) {
        uint32_t old=preview_owner.session;
        if (old<preview_owner.invalid_through) old=preview_owner.invalid_through;
        memset(&dp,0,sizeof dp);
        memset(&pv_trace, 0, sizeof pv_trace);
        memset(&pv_offers,0,sizeof pv_offers);
        memset(&preview_owner,0,sizeof preview_owner);
        preview_owner.invalid_through=old;
        pv_publish_locked();
    }
    const bool permitted = preview_check_locked();
    if (preview_owner.stop_requested && dp.phase == DP_IDLE) {
        preview_stop_only();
    } else if (permitted && preview_owner.pending) {
        preview_owner.pending = false;
        if (!dp_begin(preview_owner.plan, &s_stm_telemetry, wifi_control_now(), true))
            preview_revoke_locked("selection_rejected");
        else
            pv_trace.seq = dp.base + 1U;
    }
    pv_publish_locked();
    xSemaphoreGive(s_stm_lock);
    const dp_phase_t before = dp.phase;
    const uint64_t now = wifi_control_now();
    dp_step(now, permitted);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    trace58_after_locked(before, NULL, now);
    preview_check_locked();
    preview_finish_locked();
    xSemaphoreGive(s_stm_lock);
}

/* Terminal snapshot only. A CSV read never claims a session or extends a lease. */
static esp_err_t room114_get(httpd_req_t *req)
{
    room_row_t rows[SPEED_MAX_REPORTS];
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const unsigned count = pv_public.corrections;
    const bool pass = pv_public.phase == DP_PASS;
    const bool ok = preview_owner.finished && !preview_owner.live &&
        preview_owner.plan.ctl == MODE114_ROOM && dp.plan.ctl == MODE114_ROOM &&
        (pass || pv_public.phase == DP_ABORTED) && count && count <= SPEED_MAX_REPORTS;
    const uint32_t session = preview_owner.session, sel = preview_owner.selection;
    const uint32_t arm = dp.base + 1U, first = dp.first_pwm;
    if (ok) memcpy(rows, dp.rows, count * sizeof rows[0]);
    xSemaphoreGive(s_stm_lock);
    if (!ok) return httpd_resp_send_err(req, HTTPD_404_NOT_FOUND, "No stopped ROOM-02 record");
    if (httpd_resp_set_type(req, "text/csv; charset=utf-8") != ESP_OK ||
        httpd_resp_set_hdr(req, "Cache-Control", "no-store") != ESP_OK ||
        httpd_resp_set_hdr(req, "Content-Disposition", "attachment; filename=room02.csv") != ESP_OK)
        return ESP_FAIL;
    static const char header[] =
        "boot,session,sel,arm,phase,first_ms,count,n,ms,applied_ms,source,goal_L,goal_R,cps_L,cps_R,pm_L,pm_R\n";
    if (httpd_resp_send_chunk(req, header, sizeof header - 1U) != ESP_OK) return ESP_FAIL;
    for (unsigned i=0; i<count; ++i) {
        const room_row_t r = rows[i];
        char line[160];
        int n = snprintf(line, sizeof line,
            "%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%s,%" PRIu32
            ",%u,%u,%u,%u,%u,%u,%u,%" PRIi32 ",%" PRIi32 ",%u,%u\n",
            s_boot_id, session, sel, arm, pass ? "PASS" : "ABORTED", first, count, i+1U,
            (unsigned)r.ms, (unsigned)r.applied, (unsigned)r.source, (unsigned)r.left,
            (unsigned)r.right, r.lc, r.rc, (unsigned)r.lp, (unsigned)r.rp);
        if (n<=0 || (size_t)n>=sizeof line ||
            httpd_resp_send_chunk(req, line, n) != ESP_OK) return ESP_FAIL;
    }
    return httpd_resp_send_chunk(req, NULL, 0);
}
#endif

static void stm_uart_handle_line(const char *line)
{
    if (strncmp(line, "IMU_GYRO,", 9U) == 0) {
        stm_accept_gyro(line);
        return;
    }

#if TMR_ESP_DUTY_BENCH_ENABLED
    if (dp_active() && strncmp(line, "TEL,", 4U) != 0) {
        preview_reply(line);
        return;
    }
#endif
    if (!TMR_ESP_DUTY_BENCH_ENABLED && wifi_control_handle_response(line)) {
        return;
    }

    if (!TMR_ESP_DUTY_BENCH_ENABLED && wifi_command_handle_response(line)) {
        return;
    }

    if (stm_startup_handle_response(line)) {
        return;
    }

    if (strncmp(line, "TEL,", 4) != 0) {
        ESP_LOGI(TAG, "STM RX: %s", line);
        return;
    }

    stm_telemetry_t parsed = {0};

    if (!stm_parse_tel(line, &parsed)) {
#if TMR_ESP_DUTY_BENCH_ENABLED
        dp.have_zero = false;
        dp_cancel("invalid_tel");
#endif
        ESP_LOGW(TAG, "STM TEL rejected: %s", line);
        return;
    }

    parsed.rx_ms = (uint64_t)esp_timer_get_time() / 1000U;
    parsed.valid = true;

    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    if (s_stm_telemetry.valid &&
        (uint32_t)(parsed.t_ms - s_stm_telemetry.t_ms) > INT32_MAX) {
        s_stm_gyro.valid = false;
    }
    s_stm_telemetry = parsed;
#if TMR_ESP_DUTY_BENCH_ENABLED
    preview_tel_locked(&parsed);
#else
    const wifi_control_tel_t tel = {
        .state = strcmp(parsed.state, "ARMED") == 0 ? WIFI_CONTROL_STM_ARMED :
                 strcmp(parsed.state, "DISARMED") == 0 ? WIFI_CONTROL_STM_DISARMED : WIFI_CONTROL_STM_FAULT,
        .t_ms = parsed.t_ms, .last_seq = parsed.last_seq,
        .command_age_ms = parsed.command_age_ms,
        .vx_mmps = parsed.vx_mmps, .w_mradps = parsed.w_mradps,
        .left_pwm = parsed.left_pwm, .right_pwm = parsed.right_pwm
    };
    wifi_control_executor_tel(&s_control, &tel, wifi_control_now());
    wifi_control_cleanup_locked();
#endif
    const uint32_t count = ++s_stm_tel_count;
    xSemaphoreGive(s_stm_lock);

    ESP_LOGI(TAG,
        "STM TEL #%" PRIu32 " t_ms=%" PRIu32
        " state=%s reason=%s"
        " pwm=%" PRIi32 "/%" PRIi32
        " cps=%" PRIi32 "/%" PRIi32
        " drop=%" PRIu32 " err=%" PRIu32,
        count, parsed.t_ms, parsed.state, parsed.reason,
        parsed.left_pwm, parsed.right_pwm,
        parsed.left_cps, parsed.right_cps,
        parsed.drop, parsed.err);
}

static void stm_uart_handle_byte(uint8_t byte)
{
    if (byte == '\n') {
        if (s_stm_discard_until_lf) {
            s_stm_discard_until_lf = false;
            s_stm_rx_length = 0U;
            return;
        }

        /* CRLF 형식이면 마지막 CR을 제거한다. */
        if (s_stm_rx_length > 0U &&
            s_stm_rx_line[s_stm_rx_length - 1U] == '\r') {
            --s_stm_rx_length;
        }

        s_stm_rx_line[s_stm_rx_length] = '\0';

        if (s_stm_rx_length > 0U) {
            stm_uart_handle_line(s_stm_rx_line);
        }

        s_stm_rx_length = 0U;
        return;
    }

    if (s_stm_discard_until_lf) {
        return;
    }

    const bool embedded_cr =
        s_stm_rx_length > 0U &&
        s_stm_rx_line[s_stm_rx_length - 1U] == '\r';
    
    const bool invalid_byte =
        (byte < 0x20U && byte != '\r') || byte > 0x7eU;

    if (embedded_cr || invalid_byte) {
        ESP_LOGW(TAG, "STM RX invalid line; discard until LF");
        s_stm_rx_length = 0U;
        s_stm_discard_until_lf = true;
#if TMR_ESP_DUTY_BENCH_ENABLED
        dp_cancel("invalid_line");
#endif
        return;
    }

    if (s_stm_rx_length >= sizeof(s_stm_rx_line) - 1U) {
        ESP_LOGW(TAG, "STM RX line overflow; discard until LF");
        s_stm_rx_length = 0U;
        s_stm_discard_until_lf = true;
#if TMR_ESP_DUTY_BENCH_ENABLED
        dp_cancel("invalid_line");
#endif
        return;
    }

    s_stm_rx_line[s_stm_rx_length++] = (char)byte;
}

static void stm_startup_publish_status(void)
{
    const char *status = "FAILED";

    switch (s_stm_startup.state) {
    case STM_STARTUP_SETTLE:
        status = "SETTLE";
        break;
    case STM_STARTUP_SYNC_WAIT:
        status = "SYNC_WAIT";
        break;
    case STM_STARTUP_WAIT_DISARM_ACK:
        status = "WAIT_DISARM_ACK";
        break;
    case STM_STARTUP_WAIT_PONG:
        status = "WAIT_PONG";
        break;
    case STM_STARTUP_READY:
        status = "READY";
        break;
    case STM_STARTUP_FAILED:
    default:
        break;
    }

    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    s_stm_startup_status = status;
    xSemaphoreGive(s_stm_lock);
}

static void stm_uart_dispatch(void)
{
#if TMR_ESP_DUTY_BENCH_ENABLED
    preview_step();
    return;
#endif
    wifi_uart_test_step();
    wifi_control_step();
    wifi_command_step();
}

static void stm_uart_rx_task(void *arg)
{
    (void)arg;
    uint8_t bytes[64];

    stm_startup_begin();
    stm_startup_publish_status();

    /* 사용자 요청 seq는 부팅용 PING 다음 값부터 시작한다. */
    s_wifi_uart_next_seq = (uint32_t)(s_stm_startup.ping_seq + 1U);

    for(;;) {
        stm_startup_step((uint64_t)esp_timer_get_time() / 1000U);
        stm_uart_dispatch();

        const int count = uart_read_bytes(
            STM_UART_PORT, bytes, sizeof(bytes),
            pdMS_TO_TICKS(20)
        );

        if (count < 0) {
            wifi_control_transport_lost();
#if TMR_ESP_DUTY_BENCH_ENABLED
            preview_step();
#else
            wifi_command_finish("RX_ERROR");
#endif
            stm_startup_fail("UART read failed");
            stm_startup_publish_status();
            s_stm_rx_length = 0U;
            s_stm_discard_until_lf = true;
            vTaskDelay(pdMS_TO_TICKS(100));
            continue;
        }

        for (int i = 0; i < count; ++i) {
            stm_uart_handle_byte(bytes[i]);
        }

        stm_startup_step((uint64_t)esp_timer_get_time() / 1000U);
        stm_startup_publish_status();
        stm_uart_dispatch();
    }
}

// 0: STM control, 1: C1 USB, 2: C1 Wi-Fi, 3: C1 Wi-Fi + dashboard
#define C1_INFO_BENCH_MODE 3
#define C1_COMBINED_STM_UART 1
#if TMR_ESP_DUTY_BENCH_ENABLED && !(C1_INFO_BENCH_MODE == 0 || (C1_INFO_BENCH_MODE == 3 && C1_COMBINED_STM_UART))
#error "Preview requires STM UART and the dashboard"
#endif
#define C1_WIFI_ENABLED (C1_INFO_BENCH_MODE >= 2)
#define C1_FRAME_INTERVAL_SCANS (C1_WIFI_ENABLED ? 1U : 2U)
#define C1_WIFI_CAPTURE_MS 0U

#if C1_INFO_BENCH_MODE < 0 || C1_INFO_BENCH_MODE > 3
#error "C1_INFO_BENCH_MODE must be 0, 1, 2 or 3"
#endif
#if C1_COMBINED_STM_UART != 0 && C1_COMBINED_STM_UART != 1
#error "C1_COMBINED_STM_UART must be 0 or 1"
#endif
#if C1_INFO_BENCH_MODE == 3 && WIFI_UART_PARTIAL_TEST_MODE != 0U
#error "Disable the UART partial test in combined mode"
#endif


typedef struct {
    unsigned scan;
    unsigned bins;
    uint16_t ranges_q2[720];
} c1_bench_frame_t;

static QueueHandle_t s_c1_wifi_frames;
static SemaphoreHandle_t s_c1_capture_start;

static esp_err_t c1_scan_get(httpd_req_t *req)
{
    // The HTTP server runs this handler serially in its own task.
    static bool capture_requested;
    static c1_bench_frame_t frame;
    static unsigned char encoded[4U * ((sizeof(frame.ranges_q2) + 2U) / 3U) + 1U];
    static char line[1984];

    if (!capture_requested) {
        capture_requested = true;
        xSemaphoreGive(s_c1_capture_start);
    }

    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    if (xQueuePeek(s_c1_wifi_frames, &frame, 0) != pdTRUE || frame.scan == 0U) {
        httpd_resp_set_status(req, "204 No Content");
        return httpd_resp_send(req, NULL, 0);
    }

    const uint8_t *data = (const uint8_t *)frame.ranges_q2;
    size_t length = 0;
    if (mbedtls_base64_encode(encoded, sizeof(encoded), &length,
                              data, sizeof(frame.ranges_q2)) != 0) {
        return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "C1 encode failed");
    }

    encoded[length] = '\0';
    const uint32_t crc = esp_rom_crc32_le(0, data, sizeof(frame.ranges_q2));
    int written = snprintf(line, sizeof(line), "C1B1 %u %u %08" PRIx32 " %s\n",
                           frame.scan, frame.bins, crc, (const char *)encoded);
    if (written < 0 || (size_t)written >= sizeof(line)) {
        return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "C1 frame too large");
    }
    httpd_resp_set_type(req, "text/plain");
    return httpd_resp_send(req, line, written);
}

static httpd_handle_t s_c1_server;

static void wifi_network_ready(void)
{
    const bool combined = C1_INFO_BENCH_MODE == 3;
    if (C1_INFO_BENCH_MODE != 2) {
        server_start(combined ? 2U : WS_MAX_CLIENTS);
    }
    if (!C1_WIFI_ENABLED || s_c1_server != NULL) {
        return;
    }

    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.stack_size = 6144;
    config.max_open_sockets = combined ? 1U : 2U;
    config.max_uri_handlers = 1;
    config.lru_purge_enable = true;
    config.recv_wait_timeout = 1;
    config.send_wait_timeout = 1;
    if (combined) {
        config.server_port = 8080;
        config.ctrl_port = ESP_HTTPD_DEF_CTRL_PORT + 1U;
    }

    const httpd_uri_t scan_uri = {
        .uri = "/c1/scan",
        .method = HTTP_GET,
        .handler = c1_scan_get
    };
    ESP_ERROR_CHECK(httpd_start(&s_c1_server, &config));
    ESP_ERROR_CHECK(httpd_register_uri_handler(s_c1_server, &scan_uri));

    esp_netif_ip_info_t info;
    ESP_ERROR_CHECK(esp_netif_get_ip_info(s_netif, &info));
    ESP_LOGI(TAG, "C1 scan URL: http://" IPSTR ":%u/c1/scan",
             IP2STR(&info.ip), (unsigned)config.server_port);
}

static void wifi_network_down(void)
{
    if (C1_INFO_BENCH_MODE != 2) {
        server_stop();
    }
    if (s_c1_server != NULL) {
        ESP_ERROR_CHECK(httpd_stop(s_c1_server));
        s_c1_server = NULL;
    }
}

static void wifi_event(
    void *arg, esp_event_base_t base, int32_t id, void *event_data)
{
    (void)arg;
    (void)event_data;

#if WIFI_LINK_USE_AP
    if (base == WIFI_EVENT && id == WIFI_EVENT_AP_START) {
        wifi_network_ready();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_AP_STOP) {
        wifi_network_down();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_AP_STACONNECTED) {
        ESP_LOGI(TAG, "AP client connected");
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_AP_STADISCONNECTED) {
        ESP_LOGI(TAG, "AP client disconnected");
    }
#else
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) {
        ESP_ERROR_CHECK(esp_wifi_connect());
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        wifi_network_down();
        if (s_retry_count < 5U) {
            ++s_retry_count;
            ESP_LOGW(TAG, "STA reconnect attempt %u/5", s_retry_count);
            ESP_ERROR_CHECK(esp_wifi_connect());
        } else {
            ESP_LOGE(TAG, "STA retry limit reached; reboot to retry");
        }
    } else if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        s_retry_count = 0U;
        wifi_network_ready();
    }
#endif
}

static void c1_print_frames(void *argument)
{
    QueueHandle_t frames = (QueueHandle_t)argument;
    static c1_bench_frame_t frame;
    static unsigned char encoded[4U * ((sizeof(frame.ranges_q2) + 2U) / 3U) + 1U];

    while (xQueueReceive(frames, &frame, portMAX_DELAY) == pdTRUE) {
        if (frame.scan == 0U) {
            break;
        }
        const uint8_t *data = (const uint8_t *)frame.ranges_q2;
        size_t length = 0;
        if (mbedtls_base64_encode(encoded, sizeof(encoded), &length,
                                  data, sizeof(frame.ranges_q2)) != 0) {
            ESP_LOGW("c1_frame", "Could not encode scan %u", frame.scan);
            continue;
        }
        encoded[length] = '\0';
        uint32_t crc = esp_rom_crc32_le(0, data, sizeof(frame.ranges_q2));
        printf("C1B1 %u %u %08" PRIx32 " %s\n",
               frame.scan, frame.bins, crc, (const char *)encoded);
        fflush(stdout);
    }
    vQueueDelete(frames);
    vTaskDelete(NULL);
}

static void c1_collect_frames(uart_port_t port)
{
    QueueHandle_t frames = s_c1_wifi_frames;
    if (C1_INFO_BENCH_MODE == 1) {
        frames = xQueueCreate(1, sizeof(c1_bench_frame_t));
        if (frames == NULL) {
            ESP_LOGE("c1_scan", "Frame queue allocation failed");
            return;
        }
        if (xTaskCreate(c1_print_frames, "c1_print", 4096, frames, 1, NULL) != pdPASS) {
            ESP_LOGE("c1_scan", "Frame output task allocation failed");
            vQueueDelete(frames);
            return;
        }
    }

    static c1_bench_frame_t frame;
    uint8_t data[128];
    uint8_t point[5];
    size_t used = 0;
    bool have_scan_start = false;
    unsigned completed_scans = 0;
    const uint32_t capture_ms = C1_WIFI_ENABLED ? C1_WIFI_CAPTURE_MS : 60000U;
    const TickType_t limit_ticks = pdMS_TO_TICKS(capture_ms);
    const TickType_t start = xTaskGetTickCount();
    while(capture_ms == 0U || (TickType_t)(xTaskGetTickCount() - start) < limit_ticks) {    
        int received = uart_read_bytes(port, data, sizeof(data), pdMS_TO_TICKS(50));
        if (received < 0) {
            ESP_LOGE("c1_scan", "UART read failed");
            break;
        }
        for (int i = 0; i < received; ++i) {
            point[used++] = data[i];
            if (used < sizeof(point)) {
                continue;
            }

            unsigned flags = point[0] & 3U;
            unsigned angle_q6 = (((unsigned)point[2] << 8) | point[1]) >> 1;
            if ((flags != 1U && flags != 2U) || (point[1] & 1U) == 0U ||
                angle_q6 >= 360U * 64U) {
                memmove(point, point + 1, sizeof(point) - 1);
                used = sizeof(point) - 1;
                continue;
            }
            used = 0;
            if (flags == 1U) {
                if (have_scan_start) {
                    ++completed_scans;
                    if (completed_scans % C1_FRAME_INTERVAL_SCANS == 0U) {
                        frame.scan = completed_scans;
                        xQueueOverwrite(frames, &frame);
                    }
                }
                have_scan_start = true;
                frame.bins = 0;
                memset(frame.ranges_q2, 0, sizeof(frame.ranges_q2));
            }

            unsigned distance_q2 = ((unsigned)point[4] << 8) | point[3];
            if (have_scan_start && distance_q2 != 0U) {
                unsigned bin = ((angle_q6 + 16U) / 32U) % 720U;
                if (frame.ranges_q2[bin] == 0U) {
                    ++frame.bins;
                    frame.ranges_q2[bin] = distance_q2;
                } else if (distance_q2 < frame.ranges_q2[bin]) {
                    frame.ranges_q2[bin] = distance_q2;
                }
            }
        }
    }

    // Zero ends USB output and clears the Wi-Fi snapshot.
    frame.scan = 0U;
    xQueueOverwrite(frames, &frame);
    ESP_LOGI("c1_scan", "Capture ended after %u complete revolutions", completed_scans);
}

static void c1_read_device_info(void)
{
    const uart_port_t port = UART_NUM_2;
    const int tx_pin = 16; // ESP TX -> C1 RX
    const int rx_pin = 15; // ESP RX <- C1 TX
    const uart_config_t config = {
        .baud_rate = 460800,
        .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT
    };

    const uint8_t request[] = {0xA5, 0x50};
    const uint8_t descriptor[] = {0xA5, 0x5A, 0x14, 0x00, 0x00, 0x00, 0x04};
    uint8_t reply[sizeof(descriptor) + 20];

    ESP_ERROR_CHECK(uart_driver_install(port, 8192, 0, 0, NULL, 0));
    ESP_ERROR_CHECK(uart_param_config(port, &config));
    ESP_ERROR_CHECK(uart_set_pin(port, tx_pin, rx_pin,
                    UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE));

    const uint8_t stop_cmd[] = {0xA5, 0x25};

    vTaskDelay(pdMS_TO_TICKS(1500));

    if (uart_write_bytes(port, stop_cmd, sizeof(stop_cmd)) != (int)sizeof(stop_cmd)) {
        ESP_LOGE("c1_info", "Startup STOP TX failed");
        return;
    }
    ESP_ERROR_CHECK(uart_wait_tx_done(port, pdMS_TO_TICKS(100)));

    vTaskDelay(pdMS_TO_TICKS(100));
    ESP_ERROR_CHECK(uart_flush_input(port));

    ESP_LOGI("c1_info", "Sending GET_INFO");
    if (uart_write_bytes(port, request, sizeof(request)) != sizeof(request)) {
        ESP_LOGI("c1_info", "GET_INFO TX failed");
        return;
    }

    int count = uart_read_bytes(port, reply, sizeof(reply), pdMS_TO_TICKS(1000));
    if (count != (int)sizeof(reply)) {
        ESP_LOGW("c1_info", "Expected 27 response bytes, received %d", count);
        return;
    }
    if (memcmp(reply, descriptor, sizeof(descriptor)) != 0) {
        ESP_LOGW("c1_info", "Unexpected response header");
        ESP_LOG_BUFFER_HEX("c1_info", reply, sizeof(descriptor));
        return;
    }

    const uint8_t *info = reply + sizeof(descriptor);
    ESP_LOGI("c1_info", "GET_INFO OK model=0x%02X firmware=%u.%02u hardware=%u",
             (unsigned)info[0], (unsigned)info[2],
             (unsigned)info[1], (unsigned)info[3]);

    const uint8_t scan_cmd[] = {0xA5, 0x20};
    const uint8_t scan_header[] = {0xA5, 0x5A, 0x05, 0x00, 0x00, 0x40, 0x81};
    uint8_t header[sizeof(scan_header)];

    if (uart_write_bytes(port, scan_cmd, sizeof(scan_cmd)) != (int)sizeof(scan_cmd)) {
        ESP_LOGE("c1_scan", "SCAN TX failed");
        return;
    }

    int received = uart_read_bytes(port, header, sizeof(header), pdMS_TO_TICKS(2000));
    if (received == (int)sizeof(header) &&
        memcmp(header, scan_header, sizeof(header)) == 0) {
        ESP_LOGI("c1_scan", "SCAN accepted; streaming one frame per %u revolutions",
                 C1_FRAME_INTERVAL_SCANS);
        c1_collect_frames(port);
    } else {
        ESP_LOGW("c1_scan", "Unexpected SCAN header, received=%d", received);
        if (received > 0) {
            ESP_LOG_BUFFER_HEX("c1_scan", header, received);
        }
    }

    if (uart_write_bytes(port, stop_cmd, sizeof(stop_cmd)) != (int)sizeof(stop_cmd)) {
        ESP_LOGE("c1_scan", "STOP TX failed");
    }
}

static void c1_capture_task(void *arg)
{
    (void)arg;
    if (xSemaphoreTake(s_c1_capture_start, portMAX_DELAY) == pdTRUE) {
        c1_read_device_info();
    }
    vTaskDelete(NULL);
}

void app_main(void)
{
    if (C1_INFO_BENCH_MODE == 1) {
        c1_read_device_info();
        return;
    }

    const size_t ssid_length = strlen(WIFI_LINK_SSID);
    const size_t password_length = strlen(WIFI_LINK_PASSWORD);

    if (ssid_length == 0U || ssid_length > 32U ||
        password_length < 8U || password_length > 63U ||
        strcmp(WIFI_LINK_PASSWORD, "CHANGE_ME") == 0) {
        ESP_LOGE(TAG, "Set a valid private SSID/password in wifi_link_config.h");
        return;
    }

    if (C1_WIFI_ENABLED) {
        s_c1_wifi_frames = xQueueCreate(1, sizeof(c1_bench_frame_t));
        s_c1_capture_start = xSemaphoreCreateBinary();
        if (s_c1_wifi_frames == NULL || s_c1_capture_start == NULL) {
            ESP_LOGE(TAG, "C1 frame queue or start semaphore allocation failed");
            return;
        }
    } 
    
    if (C1_INFO_BENCH_MODE != 2) {
        s_server_lock = xSemaphoreCreateMutex();
        s_stm_lock = xSemaphoreCreateMutex();
        s_wifi_command_queue = xQueueCreate(
            WIFI_COMMAND_QUEUE_LENGTH,
            sizeof(wifi_command_request_t));
        s_wifi_command_result_queue = xQueueCreate(
            WIFI_COMMAND_RESULT_QUEUE_LENGTH,
            sizeof(wifi_command_result_t));

        if (s_server_lock == NULL || s_stm_lock == NULL ||
            s_wifi_command_queue == NULL || s_wifi_command_result_queue == NULL) {
            ESP_LOGE(TAG, "Mutex/command/result queue allocation failed");
            return;
        }
    }

    esp_err_t result = nvs_flash_init();
    if (result == ESP_ERR_NVS_NO_FREE_PAGES ||
        result == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        if (C1_WIFI_ENABLED) {
            ESP_LOGE(TAG, "C1 Wi-Fi bench NVS initialization failed: %s", esp_err_to_name(result));
            return;
        }
        ESP_ERROR_CHECK(nvs_flash_erase());
        result = nvs_flash_init();
    }
    ESP_ERROR_CHECK(result);

    if (C1_INFO_BENCH_MODE != 2) {
        s_boot_id = esp_random();
        wifi_control_executor_init(&s_control, s_boot_id);
        wifi_control_ticket_pool_init(&s_ticket_pool, s_boot_id);
    }
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());

#if WIFI_LINK_USE_AP
    s_netif = esp_netif_create_default_wifi_ap();
#else
    s_netif = esp_netif_create_default_wifi_sta();
#endif
    if (s_netif == NULL) {
        ESP_LOGE(TAG, "Network interface allocation failed");
        return;
    }

    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_event_handler_register(
        WIFI_EVENT, ESP_EVENT_ANY_ID, wifi_event, NULL));

    wifi_config_t wifi = {0};
#if WIFI_LINK_USE_AP
    memcpy(wifi.ap.ssid, WIFI_LINK_SSID, ssid_length);
    memcpy(wifi.ap.password, WIFI_LINK_PASSWORD, password_length);
    wifi.ap.ssid_len = (uint8_t)ssid_length;
    wifi.ap.channel = 6;
    wifi.ap.max_connection = 2;
    wifi.ap.authmode = WIFI_AUTH_WPA2_PSK;
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_AP));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_AP, &wifi));
#else
    memcpy(wifi.sta.ssid, WIFI_LINK_SSID, ssid_length);
    memcpy(wifi.sta.password, WIFI_LINK_PASSWORD, password_length);
    wifi.sta.threshold.authmode = WIFI_AUTH_WPA2_PSK;
    ESP_ERROR_CHECK(esp_event_handler_register(
        IP_EVENT, IP_EVENT_STA_GOT_IP, wifi_event, NULL));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &wifi));
#endif

    if (C1_INFO_BENCH_MODE == 3) {
        if (xTaskCreate(c1_capture_task, "c1_capture", 4096, NULL, 3, NULL) != pdPASS) {
            ESP_LOGE(TAG, "C1 capture task allocation failed");
            return;
        }
    }

    if (C1_INFO_BENCH_MODE == 0 ||
        (C1_INFO_BENCH_MODE == 3 && C1_COMBINED_STM_UART)) {
        stm_uart_init();
        if (xTaskCreate(stm_uart_rx_task, "stm_uart_rx", 6144, NULL, 5, NULL) != pdPASS) {
            ESP_LOGE(TAG, "STM UART RX task allocation failed");
            return;
        }
        ESP_LOGI(TAG, "Wi-Fi + STM UART RX: mode=%s boot_id=%" PRIu32,
                 WIFI_LINK_MODE_NAME, s_boot_id);
    } else if (C1_INFO_BENCH_MODE == 3) {
        s_stm_startup_status = "MONITOR";
        ESP_LOGI(TAG, "C1 + dashboard: MONITOR, STM UART disabled");
    }

#if !WIFI_LINK_USE_AP
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
#endif
    if (C1_WIFI_ENABLED) {
        ESP_LOGI(TAG, "Waiting for the first GET /c1/scan (%s)", WIFI_LINK_MODE_NAME);
    }
    ESP_ERROR_CHECK(esp_wifi_start());

    if (C1_INFO_BENCH_MODE == 2) {
        xSemaphoreTake(s_c1_capture_start, portMAX_DELAY);
        c1_read_device_info();
        return;
    }

    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(CONTROL_PUMP_MS));
        ws_schedule();
    }
}
