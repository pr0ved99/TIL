# 펌웨어 격리 빌드 도구

`Build-Firmware.ps1`은 기존 `stm32_uart_mvp/Debug`,
`stm32_uart_mvp/Release`, `esp32_uart_bridge/build`를 수정하지 않고 STM32와
ESP32 펌웨어를 빌드한다.

각 소스 트리를 `%TEMP%\tmr-fw` 아래의 짧고 고유한 경로로 복사하여 빌드하고, 로그와 주요
바이너리는 저장소 밖의 다음 경로에 보존한다.

```text
%LOCALAPPDATA%\TrackedMobileRobot\builds\<run-id>
```

보드 플래시는 수행하지 않는다.

## 실행

PowerShell 7(`pwsh`)에서 저장소 루트 `TIL`을 기준으로
`03_Firmware/tools`로 이동해 실행한다. Windows PowerShell 5.1은 이
스크립트의 경로 검증 API를 지원하지 않는다.

```powershell
pwsh
Set-Location Projects\Tracked_Mobile_Robot\03_Firmware\tools
.\Build-Firmware.ps1
```

주요 옵션은 다음과 같다.

```powershell
# 한 종류만 빌드
.\Build-Firmware.ps1 -Target STM32
.\Build-Firmware.ps1 -Target ESP32

# STM32 Release 구성 빌드
.\Build-Firmware.ps1 -Target STM32 -Configuration Release

# 프로젝트에 tracked/untracked 변경이 있으면 중단
.\Build-Firmware.ps1 -RequireClean

# 성공 후에도 임시 격리 소스와 빌드 폴더 보존
.\Build-Firmware.ps1 -KeepStage
```

스크립트가 설치 도구를 자동 탐지한다. 현재 노트북의 기본 경로는 `C:\ST`의
STM32CubeIDE 2.1.1과 `C:\esp`/`C:\Espressif`의 ESP-IDF 6.0.2다. 필요하면
다음처럼 경로를 직접 지정한다.

```powershell
.\Build-Firmware.ps1 `
  -CubeIdeHeadlessPath "C:\path\to\headless-build.bat" `
  -EspIdfProfilePath "C:\path\to\PowerShell_profile.ps1" `
  -EspPythonPath "C:\path\to\python.exe" `
  -IdfPyPath "C:\path\to\idf.py"
```

이 노트북에서는 설치 관리자가 생성한 ESP-IDF PowerShell profile이 Python과
toolchain 경로를 선택한다. 이 profile을 일반 `esp-idf\export.ps1`로 대체하지
않는다.

실패하면 non-zero 오류를 반환하고 staging 트리를 보존하며, 해당 실행의 artifact
폴더에 `failure.txt`와 생성된 로그를 남긴다. `-RequireClean`은 이 스크립트와
빌드할 펌웨어 변경을 커밋한 뒤 사용하는 것이 적절하다.

## Ubuntu · STM32용 VS Code IntelliSense 갱신

[stm32_intellisense.py](stm32_intellisense.py)는 CubeIDE의 기존 `Debug/**/subdir.mk`에서 C 소스와 옵션을 읽는다. VS Code에서 `.inc`를 따로 열어도 상위 파일에서 선언한 형식과 변수가 보이도록 각 파일의 편집기 명령에만 전용 헤더를 넣는다.

- `k1_runtime.inc`는 `main.c`의 헤더부터 `USER CODE END PV` 앞까지 읽는다.
- 구동 모드에서는 `uart_mvp_protocol.c → drive_supervisor.inc` 순서로 선언을 읽는다. 양쪽 궤도 제어에는 `drive_motion_monitor.inc`를 더한다. 그 안에서 GND180은 `ground180.inc`를, TRK183은 `track_controller.inc`를 포함한다. TRK183에서는 감독 코드가 이어서 포함하는 `drive_runtime.inc`도 등록한다.

TIL을 열어 둔 Ubuntu에서 CubeIDE 도구 경로, 빌드 옵션, 소스 목록, 또는 위 선언부가 바뀌면 TIL 루트에서 다시 실행한다. 아래 명령은 현재 설치된 CubeIDE 2.1.1 기준이다. 보드 빌드나 플래시는 실행하지 않는다.

```bash
python3 -B Projects/Tracked_Mobile_Robot/03_Firmware/tools/stm32_intellisense.py \
  --compiler /opt/st/stm32cubeide_2.1.1/plugins/*gnu-tools-for-stm32*/tools/bin/arm-none-eabi-gcc
```

로컬 `.vscode/tmr-stm32/` 안에 `compile_commands.json`과 편집기 전용 헤더를 생성한다. 새 작업 공간에서는 다음 설정을 기존 항목에 합친다. 이 노트북의 TIL 폴더에는 적용했다.

- [파일 연결](https://code.visualstudio.com/docs/languages/overview)에 따라 `.vscode/settings.json`의 `files.associations`에서 `**/stm32_uart_mvp/Core/Src/*.inc`를 `c`로 지정한다.
- [C/C++ 설정](https://code.visualstudio.com/docs/cpp/customize-cpp-settings)의 `compileCommands` 배열에 `${workspaceFolder}/.vscode/tmr-stm32/compile_commands.json`을 넣는다. 이 PC의 `ros2` 구성은 기존 ROS 헤더 경로를 유지하고 `compilerPath`와 `intelliSenseMode`의 고정값을 해제했다. C/C++ 확장이 STM32 항목에는 Arm GCC를, 기본 구성에는 기존 호스트 GCC를 선택하는지 확인한다.
- 빨간 밑줄이 남으면 저장 후 VS Code의 `Developer: Reload Window`로 캐시된 분석을 갱신한다. 로컬 확장의 이전 배경색만 남으면 `Cube Inactive Lines: Refresh`를 실행한다.
