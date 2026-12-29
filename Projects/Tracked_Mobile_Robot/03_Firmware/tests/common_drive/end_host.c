/* Host only. Check the END encoder without issuing any UART command. */
#include <drive_end.h>
#include <drive_end.h>
#include <assert.h>
#include <string.h>

static const drive_begin_t start = {
    .session = {DRIVE_OWNER_ROS2, 11, 22, 1},
    .base = 100, .offer = 1, .surface = 'G',
    .config = {
        .mode = DRIVE_MODE_PI,
        .left = {150, 180, 100, 200, false, 150},
        .right = {150, 180, 100, 200, false, 150},
        .boost_ms = 250, .auto_i_limits = true
    }
};

static void emit(const drive_begin_t *b, uint32_t index, drive_end_reason_t reason,
                 size_t bytes)
{
    const drive_end_request_t req = {b->session, reason};
    char guard[LINK44_SIZE + 2];
    char *out = guard + 1;
    for (size_t size = 0; size <= LINK44_SIZE; ++size) {
        memset(guard, '!', sizeof guard);
        int n = drive_format_end(out, size, b, index, &req);
        assert(guard[0] == '!' && out[size] == '!');
        if (size <= bytes) {
            assert(!n && (!size || !out[0]));
        } else {
            assert(n == (int)bytes && !out[bytes] && out[bytes - 1] == '\n');
            assert(strlen(out) == bytes);
            if (size == bytes + 1) assert(fwrite(out, 1, bytes, stdout) == bytes);
        }
    }
}

static void reject(const drive_begin_t *b, uint32_t index, const drive_end_request_t *req)
{
    char out[LINK44_SIZE] = "previous request";
    assert(!drive_format_end(out, sizeof out, b, index, req));
    assert(!out[0]);
}

static void invalid(void)
{
    drive_begin_t b = start;
    drive_end_request_t req = {b.session, DRIVE_END_CANCEL};
    assert(!drive_format_end(NULL, LINK44_SIZE, &b, 1, &req));
    reject(NULL, 1, &req);
    reject(&b, 1, NULL);
    reject(&b, 0, &req);
    reject(&b, LINK44_COUNT, &req);
    reject(&b, UINT32_MAX, &req);
    b.base = 0;
    reject(&b, 1, &req);
    b.base = UINT32_MAX - (LINK44_SPAN - 2U);
    reject(&b, 1, &req);
    b = start;
    const drive_end_reason_t bad[] = {
        DRIVE_END_NONE, DRIVE_END_TIME_LIMIT, DRIVE_END_TARGET_EXPIRED,
        DRIVE_END_UART_TIMEOUT, DRIVE_END_ESTOP, DRIVE_END_FAULT, (drive_end_reason_t)99
    };
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; ++i) {
        req.reason = bad[i];
        reject(&b, 3, &req);
    }
    req.reason = DRIVE_END_CANCEL;
    const drive_session_id_t invalid_ids[] = {
        {DRIVE_OWNER_NONE, 11, 22, 1}, {(drive_owner_t)99, 11, 22, 1},
        {DRIVE_OWNER_ROS2, 0, 22, 1}, {DRIVE_OWNER_ROS2, 11, 0, 1},
        {DRIVE_OWNER_ROS2, 11, 22, 0}
    };
    for (size_t i = 0; i < sizeof invalid_ids / sizeof invalid_ids[0]; ++i) {
        b.session = req.session = invalid_ids[i];
        reject(&b, 3, &req);
    }
    b = start;
    req.session = b.session;
    req.session.owner = DRIVE_OWNER_BROWSER;
    reject(&b, 3, &req);
    req.session = b.session;
    ++req.session.esp_boot;
    reject(&b, 3, &req);
    req.session = b.session;
    ++req.session.stm_boot;
    reject(&b, 3, &req);
    req.session = b.session;
    ++req.session.session_id;
    reject(&b, 3, &req);
}

int main(void)
{
    invalid();
    drive_begin_t b = start;
    char line[LINK44_SIZE];
    assert(drive_format_begin(line, sizeof line, &b) == 121);
    for (int i = 0; i < 2; ++i) {
        b.session.owner = i ? DRIVE_OWNER_ROS2 : DRIVE_OWNER_BROWSER;
        emit(&b, 3, DRIVE_END_RELEASE, 59);
        emit(&b, 3, DRIVE_END_CANCEL, 58);
        emit(&b, 3, DRIVE_END_COMPLETE, 60);
        emit(&b, 3, DRIVE_END_SOURCE_LOST, 63);
    }
    emit(&b, 1, DRIVE_END_CANCEL, 58);  /* No SET has been sent. */
    b.session = (drive_session_id_t){DRIVE_OWNER_BROWSER, UINT32_MAX, 1, 42};
    b.base = UINT32_MAX - (LINK44_SPAN - 1U);
    emit(&b, LINK44_COUNT - 1U, DRIVE_END_SOURCE_LOST, 63);
    return 0;
}
