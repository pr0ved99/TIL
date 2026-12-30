"""PC only. Exercise ESP32 BEGIN preparation and the existing TRK183 admission path."""
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "esp_duty_firmware_candidate"))
import pc


def host_source():
    src = pc.ESP.read_text(encoding="utf-8")
    unit = pc.native(src, pc.owner.host(src), preview=False)
    unit = unit[:unit.index("static void reset_fixture(void)")]
    unit = unit.replace("#define httpd_resp_set_type",
                        "#define httpd_resp_send_chunk(a,b,c) ((void)(b), ESP_OK)\n"
                        "#define httpd_resp_set_type")
    # The PC adapter omits app_main. Run only its actual boot-ID initialization.
    app = src[src.index("void app_main(void)"):]
    start = app.index("        s_boot_id = esp_random();")
    boot = app[app.rindex("    if (C1_INFO_BENCH_MODE != 2) {", 0, start):
               app.index("    ESP_ERROR_CHECK(esp_netif_init());", start)]
    fixture = (HERE / "drive_link_host.c").read_text(encoding="utf-8")
    return unit + fixture.replace("    /* APP_MAIN_BOOT */", boot)


def main():
    esp = pc.ESP.parent
    with tempfile.TemporaryDirectory() as tmp:
        probe = Path(tmp) / "drive_link.c"
        probe.write_text(host_source(), encoding="utf-8")
        exe = probe.with_suffix("")
        for flag in (1, 0):
            cmd = ["cc", "-std=c11", "-O1", "-Wall", "-Werror", "-Wno-unused-function",
                   "-fsanitize=address,undefined", "-fno-sanitize-recover=all", "-no-pie",
                   "-I", esp, "-I", esp.parent.parent / "shared", "-I", HERE,
                   f"-DTMR_TRACK183_ENABLED={flag}", probe,
                   *sorted(esp.glob("wifi_control_*.c")), "-o", exe]
            subprocess.run(cmd, check=True, timeout=30)
            subprocess.run([exe], check=True, timeout=10)
            print(f"ESP host TRK183={flag} ASan/UBSan OK")


if __name__ == "__main__":
    main()
