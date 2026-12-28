# Cube Inactive Lines

VS Code에서 현재 전처리 조건으로 제외된 C 코드의 **줄 전체**를 `#1E1E1E`로 칠한다.
`#if`부터 분기 경계나 `#endif`까지 빈 줄과 오른쪽 여백을 포함한다.
글자 색과 굵기는 기존 편집기 설정을 따른다.

펌웨어 수정 안내서에서는 Markdown 편집기와 미리보기의 C 코드 블록에 같은 CubeIDE 색을 쓴다.
함수 정의와 선언은 초록색, 호출은 연두색으로 구분한다. `#if` 분기 전체에 일반 코드 블록의
`#2F2F2F` 배경을 유지한다. 문서 내용과 복사할 코드는 그대로 남는다.

## 동작 범위

### Markdown 문서

`cubeInactiveLines.markdownRoots`에 등록한 폴더에서 언어가 `c` 또는 `C`인 코드 블록을 표시한다.
본문과 인라인 코드, 다른 언어의 코드 블록은 원래 설정을 따른다. 편집기에서는 줄 앞의 공백이
세 칸 이하인 백틱과 물결표 펜스를 찾는다. 미리보기에서는 VS Code의 Markdown 파서를 사용한다.

기존 코드와 교체 코드가 한 문서에 함께 있으므로 블록별로 문법을 읽는다. 전처리 조건을 평가하거나
헤더를 불러오지 않는다. 짧은 예제에서 생략된 타입이나 다른 파일에서 정의한 열거 상수, 복잡한
함수 포인터는 실제 C 파일과 색이 다를 수 있다. 이 기능은 Python이나 컴파일 데이터베이스 없이도 동작한다.

### C 소스

신뢰한 로컬 작업공간에서 `cubeInactiveLines.projects`에 등록된 폴더의 C 문서만 분석한다.
[libclang의 clang_getSkippedRanges](https://clang.llvm.org/doxygen/group__CINDEX.html)로 구한 줄 범위를
[VS Code isWholeLine](https://code.visualstudio.com/api/references/vscode-api#DecorationRenderOptions)으로 표시한다.
분석에는 `compile_commands.json`의 전처리 옵션과 열려 있는 파일의 저장 전 텍스트를 사용한다.
컴파일 명령을 실행하거나 소스 파일을 저장하지 않는다.

이 확장은 Linux의 STM32F446RE와 ESP32-S3 개발 환경에 맞췄다.
`/usr/bin/python3`, STM32용 `libclang-18.so.18`, ESP용 `~/.espressif/tools/esp-clang-libs` 아래의 전용 libclang과 기존 툴체인 헤더가 필요하다.

## 설치와 설정

이 폴더에서 아래 명령을 실행하면 로컬 VSIX가 만들어지고 VS Code에 설치된다.

```sh
python3 -B test_regions.py
node --test test_markdown.js
python3 package_vsix.py ~/.local/state/tmr/cube-inactive-lines
code --install-extension ~/.local/state/tmr/cube-inactive-lines/cube-inactive-lines-1.1.0.vsix
```

TIL의 `.vscode/settings.json`에 다음 설정을 병합한다. 경로는 작업공간 루트를 기준으로 한다.

```json
{
  "C_Cpp.dimInactiveRegions": true,
  "C_Cpp.inactiveRegionOpacity": 1,
  "C_Cpp.inactiveRegionBackgroundColor": "#1E1E1E",
  "cubeInactiveLines.markdownRoots": [
    "Projects/Tracked_Mobile_Robot/03_Firmware",
    "Projects/Tracked_Mobile_Robot/docs/plans"
  ],
  "cubeInactiveLines.projects": [
    {
      "root": "Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp",
      "database": ".vscode/tmr-stm32/compile_commands.json",
      "fallback": "Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/main.c"
    },
    {
      "root": "Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link",
      "database": "~/.cache/tmr/esp32_wifi_link/build/compile_commands.json",
      "fallback": "Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c"
    }
  ]
}
```

ESP32 폴더를 따로 연 창에서는 `markdownRoots`를 `["."]`으로 설정한다.
`projects`에는 두 번째 항목만 남기고 `root`를 `.`으로, `fallback`을 `main/wifi_link_main.c`로 설정한다.
`.h`와 `.inc`는 VS Code에서 C로 열려 있어야 한다. 파일 고유의 컴파일 항목이 없으면 `fallback`의 소스에서 포함한 경우에만 분석한다.

## 확인과 한계

[`ground_pi_179/README.md`](../../Projects/Tracked_Mobile_Robot/03_Firmware/tests/ground_pi_179/README.md)를
열고 `Ctrl+K V`로 미리보기를 옆에 띄운다. 양쪽에서 `g179_pi` 정의와 `ground_base_milli` 호출의 색이
다르고, `#if`와 `#elif` 사이 배경이 일정한지 확인한다. 확장을 업데이트한 창에서 표시가 바뀌지 않으면
명령 팔레트에서 `Developer: Reload Window`를 실행한다.

`TMR_K1_RUNTIME_ENABLED`가 1일 때 STM32 `main.c`의 `#if !TMR_K1_RUNTIME_ENABLED`와 그 아래 복구 분기가 어두워지는지 확인한다.
외부에서 헤더나 컴파일 데이터베이스를 바꾼 경우 명령 팔레트의 `Cube Inactive Lines: Refresh`로 다시 읽을 수 있다.
설정한 목록을 `[]`로 바꾸면 끌 수 있다. 완전히 제거하려면 `code --uninstall-extension til-local.cube-inactive-lines`를 실행한다.

화면은 편집용 데이터베이스를 기준으로 한다. GCC 고유 매크로, 응답 파일, 누락된 헤더나 오래된 설정에 따라 실제 빌드와 다를 수 있다.
분석이 실패하면 출력 창의 `Cube Inactive Lines`에서 원인을 확인한다.
