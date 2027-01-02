from wifi_samples import count

class StillWindow:
    def __init__(self):
        self.pos=self.impulse=self.since=None
        self.ready=False
    def feed(self,row):
        s=row["status"]
        pos=count(s["left_count"]),count(s["right_count"])
        now=row["monotonic_ns"]
        k=s["k1"]
        if not (s["encoder_valid"] and s["reason"]=="ESTOP_ACTIVE" and
                s["state"]=="FAULT" and s["pair41"]["state"]=="MATCH" and s["stm_connected"] and
                not s["stm_stale"] and k["valid"] and k["age_ms"]<300 and k["j8_uv"]<300000 and
                not any(s[n] for n in ("left_pwm","right_pwm","vx_mmps","w_mradps","drop"))):
            raise ValueError("stationary interlock")
        stable=k["state"]=="J7_ONLY" and 10800000<=k["j7_uv"]<=12800000
        speed=abs(s["left_cps"])+abs(s["right_cps"])
        if self.pos is None:
            self.pos=pos
        if pos!=self.pos or speed:
            if self.impulse is None:self.impulse=now
            if (self.ready or k["j7_uv"]<1_000_000 or now-self.impulse>=300_000_000 or
                speed>10 or sum(abs(a-b) for a,b in zip(pos,self.pos))>1):
                raise ValueError("unexpected encoder activity")
            self.since=None
            self.pos=pos
        if self.ready and not stable:raise ValueError("voltage changed")
        if not stable or speed:
            self.since=None
        elif self.since is None:
            self.since=now
        self.ready=self.since is not None and now-self.since>=2_000_000_000
        return self.ready
