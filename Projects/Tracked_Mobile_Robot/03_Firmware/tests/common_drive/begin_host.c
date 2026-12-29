/* Host only. The runner supplies the guide or the saved header on the include path. */
#include <drive_begin.h>
#include <drive_begin.h>
#include <assert.h>

static const drive_begin_t example = {
    .session = {DRIVE_OWNER_ROS2, 11, 22, 1},
    .base = 100, .offer = 1, .surface = 'G',
    .config = {
        .mode = DRIVE_MODE_PI,
        .left = {150, 180, 100, 200, false, 150},
        .right = {150, 180, 100, 200, false, 150},
        .boost_ms = 250, .time_limit_s = 0, .auto_i_limits = true
    }
};

static void emit(const drive_begin_t *message)
{
    char out[LINK44_SIZE];
    int n = drive_format_begin(out, sizeof out, message);
    assert(n == 121 && out[n - 1] == '\n' && out[n] == '\0');
    assert(strlen(out) == (size_t)n);
    assert(fwrite(out, 1, (size_t)n, stdout) == (size_t)n);
}

static void check_buffers(void)
{
    char guard[LINK44_SIZE + 2];
    assert(drive_format_begin(NULL, sizeof guard, &example) == 0);
    for (size_t size = 0; size <= LINK44_SIZE; ++size) {
        memset(guard, '!', sizeof guard);
        char *out = guard + 1;
        int n = drive_format_begin(out, size, &example);
        assert(guard[0] == '!' && out[size] == '!');
        if (size < 122) {
            assert(n == 0 && (!size || out[0] == '\0'));
        } else {
            assert(n == 121 && out[120] == '\n' && out[121] == '\0');
        }
    }
    assert(drive_format_begin(guard, sizeof guard, NULL) == 0 && !guard[0]);
}

static void reject(drive_begin_t bad)
{
    char out[LINK44_SIZE];
    assert(drive_format_begin(out, sizeof out, &example) == 121);
    assert(drive_format_begin(out, sizeof out, &bad) == 0 && !out[0]);
}

static void check_invalid(void)
{
#define BAD(field, value) do { drive_begin_t b = example; b.field = (value); reject(b); } while (0)
    BAD(session.owner, DRIVE_OWNER_NONE);
    BAD(session.owner, (drive_owner_t)99);
    BAD(session.esp_boot, 0);
    BAD(session.stm_boot, 0);
    BAD(session.session_id, 0);
    BAD(offer, 0);
    BAD(base, 0);
    BAD(base, UINT32_MAX - 4094U);
    BAD(surface, ',');
    BAD(config.mode, DRIVE_MODE_PWM);
    BAD(config.mode, DRIVE_MODE_P);
    BAD(config.boost_ms, 99);
    BAD(config.boost_ms, 501);
    BAD(config.time_limit_s, 61);
    BAD(config.left.launch_pm, 0);
    BAD(config.right.launch_pm, 901);
    BAD(config.right.cap_pm, 0);
    BAD(config.left.cap_pm, 901);
    BAD(config.left.kp_milli, 301);
    BAD(config.right.ki_milli, 501);
    BAD(config.left.ff_pm, 181);
    BAD(config.right.ff_auto, true);
    BAD(config.i_minus_pm, 1);
    BAD(config.i_plus_pm, 1);
#undef BAD
    drive_begin_t b = example;
    b.config.auto_i_limits = false;
    b.config.i_minus_pm = 901;
    reject(b);
    b.config.i_minus_pm = 0;
    b.config.i_plus_pm = 901;
    reject(b);
}

int main(void)
{
    check_buffers();
    check_invalid();
    emit(&example);

    drive_begin_t b = example;
    b.session = (drive_session_id_t){DRIVE_OWNER_BROWSER, UINT32_MAX, 1, 42};
    b.base = UINT32_MAX - 4095U;
    b.offer = UINT32_MAX;
    b.surface = 'A';
    b.config.left = (drive_pi_axis_t){1, 1, 0, 0, true, 0};
    b.config.right = (drive_pi_axis_t){900, 900, 300, 500, false, 0};
    b.config.boost_ms = 100;
    b.config.time_limit_s = 60;
    b.config.auto_i_limits = false;
    b.config.i_minus_pm = 0;
    b.config.i_plus_pm = 900;
    emit(&b);

    b.config.left = (drive_pi_axis_t){200, 150, 99, 4, false, 150};
    b.config.right = (drive_pi_axis_t){120, 135, 70, 250, true, 0};
    b.config.boost_ms = 500;
    b.config.time_limit_s = 2;
    b.config.i_minus_pm = 900;
    b.config.i_plus_pm = 0;
    emit(&b);
    return 0;
}
