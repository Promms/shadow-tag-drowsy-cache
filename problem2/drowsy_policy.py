"""Drowsy lines: the awake lines per set (k) of each LLC bank and private L2 for
the next interval, without gem5 (k is not a fixed number: a cost rule chooses
it per bank and L2 at every interval boundary; the way gating rules cb2 / cb2l2
stay as they are).

The cb2 cost rule (waffle_cb_policy.decide_v2) with a wake instead of a miss.
In every set the k most recently used valid lines stay awake and the others
sleep with their data. A sleeping line saves its data array's leakage share
(1 - R) of one way slot; a hit on it costs one wake, W cycles of one core and
the wake energy WAKE_J (energy CORE_W x W cycles + WAKE_J, time W cycles; upper
bound, wakes do not overlap; WAKE_J wakes a whole subarray, so it is an upper
bound for one line).
From the shadow tags' counts of the last WIN intervals (s[p] at LRU stack
position p, n intervals, scale = sets per sampled set) and a open ways, k is
the smallest value in [0, a] such that every sleeping position p in [k, a)
costs less wake energy than one way slot's data leakage saves and the
sleeping positions together cost less time than PERF_CAP of the interval:
  scale x upper(s[p]) < e_lim x n       for every p in [k, a)
  scale x upper(sum s[k:a]) < p_lim x n
  e_lim = WAY_LEAK x data share x (1 - R) x INTERVAL_S / (CORE_W x W x CYCLE_S + WAKE_J)   (hits)
  p_lim = PERF_CAP x interval cycles / W                                                   (hits)
Without a window yet (the first interval) every line is awake (k = a). Each
LLC bank and each private L2 has its own PERF_CAP for the wakes, next to the
one of its way gating, so the two together may pass 1 %.

Inputs: CORE_W, PERF_CAP, Z, WIN, WAY_LEAK_W from waffle_cb_policy (LLC);
L2_LEAK_W, L2_WAY_LEAK from l2_gate_policy (private L2); data shares 1 -
TAG_SHARE and 1 - L2_TAG_SHARE, the retention ratio R and the wake energy
WAKE_J from p2_thermal (the power model's values, CACTI-P); W is the run's wake
time (p2_fs.py --drowsy-wake, --l2-drowsy-wake).
"""
from problem2.waffle_cb_policy import CORE_W, CYCLE_S, INTERVAL_S, PERF_CAP, WAY_LEAK_W, WIN, upper
from problem2.l2_gate_policy import L2_LEAK_W, L2_WAY_LEAK
from problem2.p2_thermal import DROWSY_R as R, DROWSY_WAKE_J as WAKE_J, L2_TAG_SHARE, TAG_SHARE

CYCLES = round(INTERVAL_S / CYCLE_S)


def limits(way_leak_w, data_share, r, w):
    """(energy limit, performance limit) in hits per unit and interval."""
    return (way_leak_w * data_share * (1 - r) * INTERVAL_S / (CORE_W * w * CYCLE_S + WAKE_J), PERF_CAP * CYCLES / w)


def llc_limits(r, w):
    return limits(WAY_LEAK_W, 1 - TAG_SHARE, r, w)


def l2_limits(r, w):
    return limits(L2_LEAK_W * L2_WAY_LEAK, 1 - L2_TAG_SHARE, r, w)


def choose_k(window, a, scale, e_lim, p_lim):
    """k of one unit. window: its shadow counts per stack position of the last
    intervals (at most WIN); a: its open ways in the next interval."""
    n = len(window)
    if not n:
        return a
    s = [sum(x[p] for x in window) for p in range(len(window[0]))]
    k = a
    while k > 0 and scale * upper(s[k - 1]) < e_lim * n and scale * upper(sum(s[k - 1:a])) < p_lim * n:
        k -= 1
    return k


def decide_k(window, off, scale, e_lim, p_lim, assoc):
    """k per unit for the next interval. window: the shadow counts of the last
    intervals (oldest first, at most WIN, the newest is the interval just
    ended), each per unit and stack position; off: ways off per unit in the
    next interval (a way still being emptied counts)."""
    return [choose_k([w[u] for w in window], assoc - o, scale, e_lim, p_lim) for u, o in enumerate(off)]


if __name__ == '__main__':
    e, p = llc_limits(0.6, 10)
    assert choose_k([], 12, 8, e, p) == 12                       # no window: all awake
    z = [0] * 17
    assert choose_k([z] * 4, 16, 8, e, p) == 0                   # no hits: every line may sleep
    h = [0] * 17; h[0] = 10 ** 6
    assert choose_k([h] * 4, 16, 8, e, p) == 1                   # MRU hits only: one line awake
    h = [0] * 17; h[3] = 10 ** 6
    assert choose_k([h] * 4, 16, 8, e, p) == 4                   # hits at position 3 keep 0..3 awake
    assert decide_k([[z, h]] * 4, [0, 8], 8, e, p, 16) == [0, 4]
    print(f'LLC limits at R 0.6, W 10: energy {e:.0f}, performance {p:.0f} hits; L2 {l2_limits(0.6, 10)}; checks pass; '
          f'the runs (R {R:.4f}, W 1): LLC {llc_limits(R, 1)}, L2 {l2_limits(R, 1)}')
