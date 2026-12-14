"""Passive Space/Escape diagnostics for the first socket of one isolated control page.

No bindings for sending messages. This records arrival order on the PC. Browser
event time is a separate clock, never subtracted from a network receipt time.
"""
from datetime import datetime, timezone
import json
import re
import time

PREFIX = "tmr-release "
COMMANDS = ("ARM", "CMD", "DISARM")
OUTPUTS = ("vx_mmps", "w_mradps", "left_pwm", "right_pwm", "left_cps", "right_cps")
# The first listener runs before the page handler. The second runs after it.
# Do not prevent default behavior, stop propagation or replace any page APIs.
LISTEN = """
(() => {
  if (self !== top || location.href !== EXPECTED) return;
  const report = (type, event) => {
    const code = event.code || '';
    if (type.startsWith('key') && code !== 'Space' && code !== 'Escape') return;
    let active = null;
    try { if (typeof intent === 'boolean') active = intent; } catch (_) {}
    console.debug('tmr-release ' + JSON.stringify({
      type, code, event_ms: event.timeStamp, trusted: event.isTrusted,
      repeat: !!event.repeat, prevented: event.defaultPrevented, intent: active,
      focused: document.hasFocus(), hidden: document.hidden
    }));
  };
  for (const type of ['keydown','keyup','blur','focus'])
    window.addEventListener(type, e => report(type,e), {passive:true});
  document.addEventListener('visibilitychange', e => report('visibility',e), {passive:true});
  document.addEventListener('DOMContentLoaded', () => {
    window.addEventListener('keydown', e => report('keydown_after',e), {passive:true});
  }, {once:true});
})();
"""


def sent_fields(data):
    if not isinstance(data, str) or len(data) > 512:
        return None
    cmd, *args = data.split(",")
    if cmd not in COMMANDS:
        return None
    fields = {"cmd": cmd}
    for arg in args:
        key, _, value = arg.partition("=")
        if key in ("boot_id", "request_id", "vx_mmps", "w_mradps", "distance_mm") and re.fullmatch(r"-?[0-9]{1,10}", value):
            fields[key] = int(value)
    return fields


class Trace:
    def __init__(self, stream):
        self.stream = stream
        self.closed = False
        self.phase = None

    def write(self, event, **fields):
        if self.closed:
            return
        row = dict(monotonic_ns=time.monotonic_ns(), pc_time=datetime.now(timezone.utc).isoformat(),
                   event=event, **fields)
        self.stream.write(json.dumps(row, separators=(",", ":")) + "\n")

    def listen(self, page, origin):
        page.on("console", lambda msg: self.dom(msg.text) if msg.type == "debug" and page.url == origin else None)
        page.add_init_script(script=LISTEN.replace("EXPECTED", json.dumps(origin)))

    def dom(self, text):
        if not text.startswith(PREFIX) or len(text) > 512:
            return
        try:
            obs = json.loads(text[len(PREFIX):])
        except ValueError:
            return
        if not isinstance(obs, dict):
            return
        event = obs.get("type")
        if event in ("keydown", "keyup", "keydown_after"):
            if obs.get("code") not in ("Space", "Escape"):
                return
        elif event not in ("focus", "blur", "visibility") or obs.get("code") != "":
            return
        stamp = obs.get("event_ms")
        if type(stamp) not in (int, float) or not 0 <= stamp < 1e12:
            return
        flags = {k: obs.get(k) for k in ("trusted", "repeat", "prevented", "intent", "focused", "hidden")}
        if any(v is not None and type(v) is not bool for v in flags.values()):
            return
        self.write(event, code=obs["code"], event_ms=stamp, **flags)

    def sent(self, data):
        info = sent_fields(data)
        if info:
            self.write("sent", **info)

    def receive(self, msg):
        if not isinstance(msg, dict):
            return
        kind = msg.get("kind")
        if kind == "control_state":
            phase = {k: msg.get(k) for k in ("boot_id", "session_id", "owner_session", "control_id", "phase", "control_reason")}
            if phase != self.phase:
                self.write(kind, **phase)
                self.phase = phase
        elif kind in ("command_notice", "command_result") and msg.get("cmd") in COMMANDS:
            keys = ("boot_id", "session_id", "request_id", "cmd", "stage", "reason", "status", "seq")
            self.write(kind, **{k: msg[k] for k in keys if k in msg})
        elif msg.get("source") == "STM_UART" and "kind" not in msg:
            keys = ("boot_id", "startup_state", "stm_connected", "stm_stale", "stm_age_ms",
                    "stm_age_limit_ms", "stm_t_ms", "tel_count", "state", "reason", "last_seq",
                    "command_age_ms", "encoder_valid", "err", "drop", *OUTPUTS)
            self.write("tel", **{k: msg.get(k) for k in keys})

    def finish(self):
        self.write("closed")
        self.closed = True
