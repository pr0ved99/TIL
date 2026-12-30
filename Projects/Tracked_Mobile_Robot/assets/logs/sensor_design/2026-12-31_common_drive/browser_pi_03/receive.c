/* Appended to the ESP host fixture. Feed the actual USB K1 lines with or
 * without 544. One process per case to keep the receiver state independent. */
int main(int argc, char **argv)
{
    assert(argc == 2);
    const bool omit = !strcmp(argv[1], "skip544");
    mock_roots();
    for (unsigned seq = 543; seq <= 546; ++seq) {
        char line[128];
        assert(fgets(line, sizeof line, stdin));
        line[strcspn(line, "\r\n")] = 0;
        if (omit && seq == 544) continue;
        mock_now_ms = 1000 + (seq - 543) * 100;
        stm_accept_k1(line);
        assert(s_stm_k1.seq == seq && s_stm_k1.valid);
        assert(!strcmp(s_stm_k1.state, "BOTH_HIGH"));
        if (seq == 543) s_dv1.owner.phase = DRIVE_ACTIVE;
        const char *record = history183[(history183_head - 1) % HISTORY183_CAP].text;
        assert(!strcmp(record, omit && seq == 545 ? "X,gap" : line));
        if (omit && seq >= 545) {
            assert(s_dv1.failure && !strcmp(s_dv1.failure, "k1_changed"));
            assert(preview_owner.stop_requested && s_dv1.owner.phase == DRIVE_CLOSING);
        } else {
            assert(!s_dv1.failure && !preview_owner.stop_requested);
            assert(s_dv1.owner.phase == DRIVE_ACTIVE);
        }
    }
    puts(omit ? "ESP 543/545/546: X,gap -> k1_changed, stop requested"
              : "ESP 543/544/545/546: active");
}
