/* The host drives real UART framing, trial dispatch, status_json and PAGE. */
#if TMR_ESP_DUTY_BENCH_ENABLED
static void inject_record(const char *line)
{
    while (*line) stm_uart_handle_byte((uint8_t)*line++);
}

static void interleave(void)
{
    s_stm_startup_status="READY";
    preview_owner.live=true;
    preview_owner.boot=s_boot_id;
    dp.phase=DP_ARM;
    dp.base=10;
    dp.waiting=true;
    inject_record("ACK,seq=11,type=ARM,t_ms=1\n");
    assert(dp.phase==DP_ZERO && !dp.waiting && !dp.failure);
    dp.waiting=true;
    inject_record("K1,seq=1,ms=1,valid=1,j7_uv=0,j8_uv=0,state=BOTH_LOW,reason=-\r\n");
    assert(s_stm_k1.valid);
    inject_record("K1,seq=2,invalid\n");
    assert(!s_stm_k1.valid);
    inject_record("IMU_GYRO,rx_ms=1,seq=3,x_mrad_s=0,y_mrad_s=0,z_mrad_s=1\n");
    assert(s_stm_gyro.valid && !s_stm_tel_count && !dp.failure && dp.waiting);
    assert(dp.phase==DP_ZERO && dp.last_ack_tick==1);
    inject_record("ACK,seq=12,type=CMD,t_ms=2\n");
    assert(!dp.failure && dp.phase==DP_START && dp.last_ack_tick==2 && !dp.waiting);
    inject_record("unexpected\n");
    assert(dp.failure && dp.phase==DP_STOP);
}
#endif

int main(int argc, char **argv)
{
    mock_roots();
    s_stm_discard_until_lf=false;
    s_boot_id=99;
    if (argc==2 && !strcmp(argv[1],"page")) {
        httpd_req_t req={0};
        assert(page_get(&req)==ESP_OK && http_page==PAGE);
        fputs(PAGE,stdout);
        return 0;
    }
#if TMR_ESP_DUTY_BENCH_ENABLED
    if (argc==2 && !strcmp(argv[1],"interleave")) {
        interleave();
        return 0;
    }
#endif
    char json[STATUS_JSON_SIZE];
    int ch;
    while ((ch=getchar()) != EOF) {
        if (ch=='@') {
            assert(scanf("%" SCNu64,&mock_now_ms)==1 && getchar()=='\n');
        } else if (ch=='?') {
            assert(getchar()=='\n');
            assert(status_json(json,8)==-1);
            int length=status_json(json,sizeof json);
            assert(length>0 && (size_t)length==strlen(json) && !mock_lock_depth);
            assert(status_json(json,(size_t)length)==-1);
            assert(status_json(json,sizeof json)==length);
            puts(json);
        } else {
            do {
                stm_uart_handle_byte((uint8_t)ch);
            } while (ch!='\n' && (ch=getchar())!=EOF);
        }
    }
    return 0;
}
