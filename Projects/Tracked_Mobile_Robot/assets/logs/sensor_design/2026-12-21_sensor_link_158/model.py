"""PC arithmetic for one valid 400 CPS pivot window, without device access."""
from dataclasses import dataclass


# Units of 0.001 per mille for base and P, 0.000001 per mille for I.
BASE = 79098
GAIN_P, GAIN_I, SCALE = 100, 200, 1000000
CAP = 100
LEFT_REVERSE_OFFSET = 4000


@dataclass(frozen=True)
class Proposal:
    offset: bool = False
    sync: str = 'off'  # 'integrated' compares an alternative to 'bounded'.


def signs(turn):
    return {'A': (-1, 1), 'D': (1, -1)}[turn]


def trim(lead):
    """Right is ahead when lead is positive. Return the reduction in 0.1 per mille."""
    if abs(lead) >= 100:
        raise ValueError('ground_skew')
    amount = min(40, max(0, abs(lead) - 10))
    return (amount, 0) if lead < 0 else (0, amount)


def update(turn, previous, travel, physical_cps, dt_ms, proposal):
    """Compute a pair atomically. Invalid inputs raise and yield no new state."""
    if not 100 <= dt_ms <= 120 or any(not 0 <= d < 2100 for d in travel):
        raise ValueError('window or travel')
    if proposal.sync not in ('off', 'integrated', 'bounded'):
        raise ValueError('mode')
    reduction = trim(travel[1] - travel[0])
    outputs, integrals = [], []
    for i, sign in enumerate(signs(turn)):
        cps = sign * physical_cps[i]
        if not 0 < cps < 1000:
            raise ValueError('speed or direction')
        base = BASE + (LEFT_REVERSE_OFFSET if proposal.offset and i == 0 and sign < 0 else 0)
        # Comparator only: decrease P and I reference by up to 40 CPS.
        error = 400 - cps - (reduction[i] if proposal.sync == 'integrated' else 0)
        p = (base + GAIN_P * error) * 1000
        if p < SCALE // 2:
            raise ValueError('nonpositive P')
        old = previous[i]
        candidate = min(12 * SCALE, max(-10 * SCALE, old + GAIN_I * error * dt_ms))
        blocked = ((error > 0 and p + candidate >= CAP * SCALE) or
                   (error < 0 and p + candidate < SCALE // 2))
        integral = old if blocked else candidate
        raw = min(p + integral, CAP * SCALE)
        if proposal.sync == 'bounded':
            raw -= reduction[i] * (SCALE // 10)
        if raw < SCALE // 2:
            raise ValueError('nonpositive PI')
        outputs.append(sign * ((raw + SCALE // 2) // SCALE))
        integrals.append(integral)
    return tuple(outputs), tuple(integrals)
