#include "../../../shared/motor_bench.h"
#if TMR_TRACK183_ENABLED
#include "track_control_page.inc"
#elif TMR_DRIVE_LINK_ENABLED
#include "air48.inc"
#else
#include "duty176.inc"
#endif
