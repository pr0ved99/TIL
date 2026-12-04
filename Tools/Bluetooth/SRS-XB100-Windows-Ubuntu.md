# HP Victus 듀얼부팅 · SRS-XB100 스테레오 인수인계

**Ubuntu Codex가 처음 할 일** — Windows에서 넘어온 첫 부팅 상태를 기록하고, 이전에 소리가 났던 주 스피커의 **기존 페어링**으로 좌우 재생을 한 번 시험한다. 첫 시도 결과를 남긴 뒤에만 컨트롤러 리셋 전후를 비교한다.

**마지막 Windows 관측은 2026-12-05 00:05:25 KST.** Bluetooth 설정에는 SRS-XB100이 ‘연결됨’으로 표시됐다. 스테레오 드라이버도 등록됐지만 Windows 오디오 출력은 `Unplugged (8)`여서 재생할 수 없었다. Ubuntu와 iPhone에서는 사용자가 두 대의 소리를 들었다. **Windows에서 두 대의 실제 재생, 이어서 Windows → Ubuntu → Windows 왕복 후 재생까지 확인해야 완료다.**

## 장비와 검증 조건

| 항목 | 이번 시험에서 사용한 구성 |
| --- | --- |
| 노트북 | HP Victus 15-fb0xxx, SKU `6L2A4PA#AB1`, 보드 `8A3C`, BIOS `F.26` |
| Bluetooth | MediaTek MT7921 계열, 내장 USB `13d3:3567`. 주 스피커 주소는 `…:13:75:09`로 끝난다. |
| Windows 실측 | Windows 11 Home 26H2, 빌드 `26300.9974`. MediaTek 드라이버 `1.3.17.162` (2024-04-26), `oem35.inf`, 장치 문제 코드 0 |
| Ubuntu 인수인계 기준 | Ubuntu 24.04.5 LTS, 커널 `7.0.0-44-generic`, BlueZ 5.72, PipeWire 1.0.5, WirePlumber 0.4.17 |
| 스피커 | Sony SRS-XB100 두 대를 ST PAIR로 구성. 두 대의 ST PAIR 등이 켜지고, 노트북은 주 스피커 하나에 연결한다. Windows 점검 당시 사용자가 ST PAIR 완료와 iPhone Bluetooth 꺼짐을 확인했다. [Sony 스테레오 페어 안내](https://helpguide.sony.net/speaker/7856/v1/en/contents/TP1000948043.html) |

## Windows Codex가 수행한 작업

시각은 한국 시간이다. 아래 시험은 Ubuntu가 Windows의 키에 맞춰 두 스피커 재생을 확인한 **이후**에 진행했다. 이 구간에서는 기존 등록을 유지했다.

| 시각 | 수행한 작업 | 결과 |
| --- | --- | --- |
| 12/04 15:51 | 장치 관리자와 Bluetooth API에서 초기 상태 조회 | 저장된 주 스피커는 `Remembered=True`, `Authenticated=True`, `Connected=False`. Windows에서 활성화된 스피커 서비스 0개, 현재 출력 목록에 Sony 없음. |
| 15:51:45 | 내장 MediaTek Bluetooth 장치만 `pnputil /restart-device`로 재시작 | 종료 코드 0. 직후에도 스피커는 미연결, Sony 출력 없음. |
| 15:54:07 | 기존 등록에 A2DP Audio Sink 서비스(UUID `0000110b-0000-1000-8000-00805f9b34fb`)를 `BluetoothSetServiceState`로 활성화 | API 반환 0, 활성 서비스 0 → 1. 이후 별도 RFCOMM 서비스 조회는 시간 초과. RFCOMM 조회는 음악 재생 시험과 별개다. [Microsoft 서비스 활성화 API](https://learn.microsoft.com/en-us/windows/win32/api/bluetoothapis/nf-bluetoothapis-bluetoothsetservicestate) |
| 15:55:29 이후 | Windows의 A2DP 장치, 소리 제어판, Core Audio 출력을 각각 확인 | `SRS-XB100` MEDIA 장치에 Microsoft `BthA2dp` 드라이버가 시작됨. Sony 재생 장치도 생성됐지만 상태는 `Unplugged (8)`. |
| 12/05 00:00–00:01 | 소리 제어판 → 재생 → SRS-XB100 → **연결**. 이어서 Sony A2DP MEDIA 장치만 재시작 | 오디오 장치 재시작 종료 코드 0. 출력은 계속 8. 주 스피커에 대한 Windows 시스템 로그 `BTHUSB` 이벤트 16 **상호 인증 실패**가 12/04 15:56:29, 12/05 00:00:35, 00:01:23에 기록됨. |
| 00:04:37–00:05:25 | Windows Bluetooth 설정에서 Sony 연결 끊기 → 같은 등록으로 다시 연결. 전체 Core Audio 출력 재조회 | Bluetooth는 ‘페어링됨’ → ‘연결됨’. 마지막 관측까지 새 이벤트 16은 없었지만 Sony 출력은 계속 8. 기본 출력은 AMD Display, 기본 입력은 내장 AMD Microphone Array. Windows 좌우 재생 미검증. |

**현재 막힌 지점은 스테레오 출력을 여는 단계다.** 장치가 등록됐고 드라이버의 문제 코드도 0이지만, Core Audio는 출력이 `Active (1)`이어야 스트림을 열 수 있다. 이벤트 16은 해당 시각의 상호 인증 실패를 보여 준다. 저장 키 불일치가 재발했는지, OS 전환 후 컨트롤러 상태가 영향을 주는지는 열려 있다. Windows에서 완전 종료 후 직접 부팅하는 비교는 사용자가 당시 종료하기 어려워 보류했다. [Microsoft 출력 장치 상태 정의](https://learn.microsoft.com/en-us/windows/win32/coreaudio/device-state-xxx-constants)

## Ubuntu에서 이미 성공한 조건

이 절은 이전 Ubuntu 세션의 인수인계와 사용자 청취 확인에 근거한다.

1. 같은 내장 컨트롤러에서 Windows를 거친 뒤 AOSP 확장 버전이 `0.96`, Linux의 `/sys/class/bluetooth/hci0/reset` 수행 뒤 `1.00`으로 관측됐다. 당시 USB 장치만 리셋했을 때는 `0.96`이 유지됐다. 두 값은 컨트롤러가 보고한 확장 버전이며, 이것만으로 원인을 판정할 수 없다.
2. 앞선 Ubuntu 세션에서 주 스피커의 Windows·Ubuntu BR/EDR 키가 실제로 달랐다. 기존 BlueZ 기록을 관리자 전용으로 백업하고 해당 장치의 `[LinkKey]`를 Windows 쪽과 맞춘 뒤 그 등록으로 시험했다. **지금 비교할 기준은 이 등록이다.** 스피커를 초기화하거나 새로 페어링하면 비교 조건이 바뀐다.
3. 중간에는 `AVDTP Permission denied (13)`, 출력이 떠도 `AVDTP Start: Connection timed out (110)`, 통화용 모노 프로필만 남는 증상이 있었다. 최종 성공 조건은 **컨트롤러 리셋 + 내장 마이크 선택 + 주 스피커 A2DP/SBC 연결**이었다. 6초 좌우 테스트 중 Bluetooth 전송이 `active`였고 사용자가 양쪽에서 소리를 들었다. Chrome 출력도 같은 스피커로 배정된 것을 확인했다.

## Ubuntu Codex 실행 순서

**1. 첫 부팅 상태를 남긴다.** 두 스피커의 ST PAIR와 iPhone Bluetooth 꺼짐을 확인한다. 아래는 조회 명령이다. 부팅 직후 상태와 연결 시도 시각을 함께 남기면 나중에 리셋 효과를 비교할 수 있다.

```bash
date --iso-8601=seconds
uname -r
lsusb -d 13d3:3567
bluetoothctl list
bluetoothctl show
bluetoothctl devices Paired
busctl --system tree org.bluez
wpctl status
journalctl -k -b --no-pager | grep -Ei 'Bluetooth|btusb|AOSP' | tail -60
```

**2. 기존 등록으로 먼저 재생한다.** 아래 두 변수는 예시다. 첫 단계에서 확인한 실제 HCI 이름과 `…:13:75:09`로 끝나는 주 스피커의 전체 주소를 넣고, `busctl tree`에서 해당 장치 경로를 확인한다. 이미 연결돼 있다면 프로필과 재생부터 확인한다.

```bash
controller=hci0
speaker='기존 등록의 주 스피커 주소'
speaker=${speaker^^}
device="/org/bluez/$controller/dev_${speaker//:/_}"
bluetoothctl info "$speaker"
busctl --system --timeout=18s call org.bluez "$device" \
  org.bluez.Device1 ConnectProfile s 0000110b-0000-1000-8000-00805f9b34fb
wpctl status
pactl list cards
pactl list short sinks
```

입력을 내장 마이크로 두고 Sony 카드의 활성 프로필이 A2DP/SBC인지 확인한다. `pactl list short sinks`에서 확인한 Sony 출력 이름을 아래에 넣어 낮은 볼륨으로 좌·우를 한 번씩 재생한다. 왼쪽과 오른쪽이 각각 어느 스피커에서 들렸는지 사용자에게 확인한다. 테스트 중 다른 터미널에서 `busctl --system tree org.bluez`로 주 스피커 밑의 전송 경로를 찾아 `busctl --system get-property org.bluez <전송경로> org.bluez.MediaTransport1 State`로 `active` 여부를 기록한다. [BlueZ ConnectProfile](https://github.com/bluez/bluez/blob/master/doc/org.bluez.Device.rst)

```bash
PULSE_SINK='실제 Sony 출력 이름' speaker-test -D pulse -c 2 -t wav -l 1
```

**3. 첫 시도가 실패할 때만 복구 전후를 비교한다.** 먼저 실패 시각과 아래 로그를 저장한다. USB ID `13d3:3567`과 같은 컨트롤러인지 `udevadm`의 부모 장치 정보로 확인한다. `reset`이 있고 내장 어댑터가 맞을 때 아래 리셋을 한 번 수행한다. 같은 어댑터를 쓰는 Bluetooth 입력 장치도 잠시 끊길 수 있다.

```bash
journalctl -b -u bluetooth --since '5 minutes ago' --no-pager
journalctl --user -b -u wireplumber -u pipewire --since '5 minutes ago' --no-pager
udevadm info --attribute-walk --path="/sys/class/bluetooth/$controller"
# 위에서 대상 컨트롤러를 확인한 뒤 실행
test -e "/sys/class/bluetooth/$controller/reset" &&
  printf '1\n' | sudo tee "/sys/class/bluetooth/$controller/reset" >/dev/null
```

컨트롤러가 다시 올라오면 HCI 이름과 장치 경로를 다시 확인하고 2단계를 반복한다. 인증 실패가 재현되면 기존 관리자 백업과 대상 등록의 일치 여부부터 로컬에서 검증해 **같음/다름**만 남긴다. 인증은 지나가고 AVDTP Start에서 시간 초과가 나면 전송 상태, 프로필, PipeWire 출력을 중심으로 조사한다. 첫 시도부터 양쪽이 들리면 그 조건 그대로 다음 OS로 넘어간다.

## Windows로 돌아와서 판정할 것

1. **OS 전환 직후**에는 기존 Sony 등록으로 한 번 연결한다. 시각과 함께 Sony 출력의 `State`, 같은 시간대의 주 스피커 `BTHUSB` 이벤트 16 유무를 적는다. 출력이 `1`이면 내장 마이크와 Sony 출력을 선택하고 낮은 볼륨으로 좌·우 실청을 확인한다.
2. 상태 `8`이 계속되면 **별도 비교로**, 사용자가 작업을 저장하고 종료할 수 있을 때 Windows에서 `shutdown /s /t 0`으로 완전 종료한 뒤 Ubuntu를 거치지 않고 Windows로 직접 부팅한다. 같은 조건으로 한 번 연결하고 결과를 비교한다. 이 시험은 아직 수행 전이다. [Microsoft 완전 종료 안내](https://learn.microsoft.com/en-us/troubleshoot/windows-client/setup-upgrade-and-drivers/fast-startup-causes-system-hibernation-shutdown-fail)
3. 직접 부팅에서도 **새 인증 실패가 반복**되면 기존 본딩이 양쪽에서 어떻게 사용되는지부터 확인한다. 인증 오류 없이 출력만 `8`이면 Windows 오디오 연결과 HP 지원 드라이버를 확인한다. 현 드라이버는 이 보드·USB ID에 명시된 HP 패키지의 MT7921 버전과 같다. 드라이버 변경은 별도 시험으로 기록한다. [HP 패키지 적용 대상](https://ftp.hp.com/pub/softpaq/sp153501-154000/sp153771.cva)
4. Windows 재생에 성공하면 **Windows → Ubuntu → Windows** 순으로 기존 등록을 사용해 양쪽에서 실제 재생을 반복한다. 각 부팅에서 `경로 / 컨트롤러 리셋 여부 / 출력 상태 / 좌·우 실청 / 새 오류`를 기록한다. 수동 리셋이 필요했다면 그것도 결과에 포함한다.

## 원본 기록을 다시 볼 때

Windows 계정의 `%TEMP%\codex-srs-xb100\windows-handoff\`에 이 세션의 원본이 있다. Ubuntu에서 Windows 볼륨을 읽기 전용으로 열었다면 `Users/<Windows 사용자>/AppData/Local/Temp/codex-srs-xb100/windows-handoff/`에 해당한다. 임시 파일이 정리된 경우에는 위의 시각과 측정값을 기준으로 새 결과를 비교한다.

| 파일 | 확인할 내용 |
| --- | --- |
| `baseline.json`, `adapter-restart.json`, `after-adapter-restart.json` | Windows 빌드, 어댑터, 주 스피커 전체 주소, 초기 출력, 어댑터 재시작 전후 |
| `a2dp-enable.json` | 서비스 UUID, API 성공, 서비스 수 0 → 1 |
| `snapshot-20261205-000525.json` | 마지막 연결, 모든 출력 상태, 기본 입력·출력, 주 스피커 인증 실패 3건 |
| `Check-Xb100.ps1` | Windows에서 현재 등록, 출력 및 부팅 이후의 주 스피커 이벤트를 조회하고 새 스냅샷 저장. 기존 폴더에서 `.\Check-Xb100.ps1`로 실행한다. 같은 폴더의 `CoreAudioInspect.cs`와 상위 폴더의 `Xb100Bluetooth.cs`가 필요하다. |
