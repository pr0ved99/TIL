"""Run one accepted Nav2 goal through an ordered, non-blocking DV1 transport.

Feed poll() every reply, and also between replies. write() submits one frame,
never calls back into the executor. No socket, reconnect or retry here.
"""
import time

from drive_converter import VALID_MS
from nav2_input import ABORTED, CANCELING, CANCELED, SUCCEEDED, NS_PER_MS


class Motion:
    def __init__(self, adapter, write, *, steady=time.monotonic_ns):
        self.adapter = adapter
        self.pc = adapter.pc
        self.write = write
        self.steady = steady
        self.handle = self.cancel_rpc = None
        self.last_view = self.outstanding = self.closing = None
        self.failed = False
        self.cancel_requested = False
        self.outcome = None

    def _cancel_action(self):
        # Do not race an action that has already reported a terminal status.
        result = self.adapter.result
        if (not self.cancel_requested and self.handle.status < CANCELING
                and not (result and result.done())):
            self.cancel_requested = True
            self.cancel_rpc = self.handle.cancel_goal_async()

    def _send(self, frame):
        if frame:
            if self.outstanding is None:
                self.outstanding = self.steady()
            try:
                self.write(frame)
            except Exception:
                self.failed = True  # Unknown delivery. Never retry on this transport.
                raise

    def start(self, handle, idle):
        if self.handle is not None or not handle.accepted:
            raise ValueError("one accepted goal required")
        self.handle = handle
        try:
            self.last_view = self.steady()
            self._send(self.adapter.accepted(handle, idle))
        except Exception:
            self.failed = True
            self._cancel_action()
            raise

    def poll(self, view=None, *, cancel=False):
        """Stop before requesting action cancellation. Drain replies after RELEASE."""
        if self.handle is None or self.failed:
            raise RuntimeError("no active motion executor")
        if self.complete:
            return
        try:
            self._poll(view, cancel)
        except Exception:
            # A malformed reply or failed write cannot justify another SET.
            # A transport failure is never evidence of standstill or return.
            release = self.adapter.cancel()
            try:
                if not self.failed:
                    self._send(release)
            finally:
                self.failed = True
                self._cancel_action()
            raise

    def _poll(self, view, cancel):
        now = self.steady()
        adapter, pc = self.adapter, self.pc
        if not pc.cause:
            # Check elapsed time BEFORE consuming a late reply. Status traffic
            # must not refresh an unacknowledged command, or vice versa.
            if now - self.last_view >= VALID_MS * NS_PER_MS:
                adapter.reason = adapter.reason or "state_timeout"
            elif self.outstanding is not None and now - self.outstanding >= VALID_MS * NS_PER_MS:
                adapter.reason = adapter.reason or "ack_timeout"
            elif cancel:
                adapter.reason = adapter.reason or "cancel"
        frame = adapter.poll(view)
        if view is not None and view.get("kind") == "pv_state":
            self.last_view = now
        if pc.drive.last_ack == pc.drive.q:
            self.outstanding = None
        self._send(frame)
        if not pc.cause:
            return
        if self.closing is None:
            self.closing = now
            self._cancel_action()
        if now - self.closing >= 3_000_000_000:
            raise TimeoutError("missing DV1 stop or Nav2 result")
        if self.cancel_rpc is not None:
            if not self.cancel_rpc.done():
                return
            ack = self.cancel_rpc.result()
            if ack.return_code or not any(bytes(c.goal_id.uuid) == bytes(self.handle.goal_id.uuid)
                                          for c in ack.goals_canceling):
                raise RuntimeError("unconfirmed action cancellation")
        # Drive only sets abort_reason after a verified LINK_ABORTED stop.
        # Let the transport close the owner while the Nav2 result is draining.
        aborted = pc.drive.finished and bool(pc.abort_reason)
        if not (pc.returned or pc.limit_confirmed or aborted) or not adapter.result.done():
            return
        result = adapter.result.result()
        status, code = result.status, result.result.error_code
        if (pc.limit_confirmed or aborted) and status in (CANCELED, ABORTED, SUCCEEDED):
            self.outcome = "controller_abort" if aborted else "time_limit"
        elif (status, code) == (SUCCEEDED, 0) and pc.cause in ("succeeded", "terminal_status"):
            self.outcome = "arrived"
        elif (status, code) == (CANCELED, 0) and pc.cause not in ("succeeded", "terminal_status"):
            self.outcome = "canceled"
        elif status == ABORTED and self.cancel_rpc is None:
            self.outcome = "aborted"
        else:
            raise RuntimeError(f"unexpected Nav2 result {status}, {code} after {pc.cause}")

    @property
    def complete(self):
        """Settled action and verified stop. Check arrived separately and observe slot closure."""
        return self.outcome is not None

    @property
    def arrived(self):
        return self.outcome == "arrived"
