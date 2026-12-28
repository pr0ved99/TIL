/* Called only by the HTTP server task. A bounded page avoids streaming an
 * entire backlog on the WebSocket server. No owner, session or UART writes. */
static esp_err_t history183_get(httpd_req_t *req)
{
    static char page[HISTORY183_PAGE];
    char query[48];
    uint32_t boot = 0;
    uint64_t after = 0;
    if (httpd_req_get_url_query_len(req)) {
        if (httpd_req_get_url_query_str(req, query, sizeof query) != ESP_OK ||
            strncmp(query, "boot=", 5)) return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "cursor");
        const char *p = query + 5;
        if (!wifi_command_parse_u32(&p, &boot) || strncmp(p, "&after=", 7))
            return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "boot");
        p += 7;
        if (!*p) return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "after");
        while (*p) {
            unsigned digit = (unsigned)(*p++ - '0');
            if (digit > 9 || after > (UINT64_MAX - digit) / 10U)
                return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "after");
            after = 10U * after + digit;
        }
    }
    int n = history183_page(page, sizeof page, boot, after);
    if (n < 0) return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "cursor");
    httpd_resp_set_type(req, "text/plain");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    return httpd_resp_send(req, page, n);
}
