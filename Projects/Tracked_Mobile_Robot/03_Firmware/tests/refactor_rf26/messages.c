/* The Python driver supplies the actual parser and its direct dependencies. */
static void check_one(const uint8_t *data, size_t length, bool valid)
{
    pv_message_t msg = {0};
    bool ok = PARSE(data, length, &msg);
    if (valid) assert(ok);
    printf("%d %d %u %u %u %u %u %d %d %d %d %d %d %d %u %u %d %u\n",
           ok, msg.op, msg.boot, msg.session, msg.request, msg.ticket, msg.selection,
           msg.plan.mode, msg.plan.target, msg.plan.direction, msg.plan.low, msg.plan.high,
           msg.plan.step, msg.plan.ground.cps, msg.plan.ground.seconds, msg.plan.ground.limit,
           msg.plan.ctl, msg.plan.track_pair);
}

int main(void)
{
    const char *const inputs[] = {
        "BV,GROUND,b=42,s=1,q=1,k=2,d=F,cps=400,sec=5,limit=2100,start=90,ctl=PI_GROUND",
        "BV,GROUND,b=4294967295,s=1,q=2,k=4,d=F,cps=500,sec=5,limit=2600,start=90,ctl=PI_GROUND",
        "BV,HOLD,b=42,s=1,q=3,k=5,sel=2",
        "BV,RELEASE,b=42,s=1,q=4,sel=2"
    };
    const uint8_t mutations[] = {0, 0x20, 0x7f, 0xff, '0', '1', '9', '-', ',', '='};
    for (size_t i = 0; i < sizeof inputs / sizeof inputs[0]; ++i) {
        uint8_t text[WIFI_COMMAND_MAX_FRAME_SIZE + 1];
        size_t length = strlen(inputs[i]);
        memcpy(text, inputs[i], length);
        check_one(text, length, true);
        for (size_t n = 0; n < length; ++n) {
            check_one(text, n, false);
            for (size_t j = 0; j < sizeof mutations; ++j) {
                text[n] = mutations[j];
                check_one(text, length, false);
            }
            text[n] = inputs[i][n];
        }
        text[length] = ',';
        check_one(text, length + 1, false);
        check_one(text, sizeof text, false);
    }
}
