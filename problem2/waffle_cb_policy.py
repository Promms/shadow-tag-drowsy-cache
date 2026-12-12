"""Cost-benefit way shutdown: our change to [WF] Algorithm 1, without gem5.

Algorithm 1 compares a bank's miss ratio with two fixed numbers (0.025 /
0.04). Here a bank shuts one more way when the misses this adds cost less
energy than the way leaks, and turns one way back on when the misses it would
save cost more. The rule uses physical quantities of the chip rather than
two tuned ratios.

Estimate of the misses: shadow tags (BankPowerController shadow_sets) keep an
LRU stack of the full 16 ways for 32 sampled sets per bank. With `a` open
ways, closing one turns the hits at stack position a - 1 into misses and
opening one saves the hits at position a (LRU stack property). Counts of the
sampled sets are scaled by sets / sampled sets.

Per bank and interval (2M cycles, as Algorithm 1):
  saved   = WAY_LEAK_W * INTERVAL_S                       (J, one way)
  E_miss  = CORE_W * MISS_S + DRAM_J                      (J, one miss)
  limit   = min(saved / E_miss, PERF_CAP * INTERVAL_S / MISS_S)   (misses)
  off  when est(a - 1) + Z * sd < limit  and fewer than WAY_LIMIT ways off
  on   when est(a) - Z * sd > limit      and a way is off
  est(p) = scale * hits(p), sd = scale * sqrt(hits(p)) (sampling error)
The two tests read different stack positions, so a way just shut is not
turned on again at the next interval unless its hits rise.

Inputs (measured on our finished runs, 2026-11-30):
  WAY_LEAK_W  LLC bank leakage at 68.6 C (mean LLC temperature, bodytrack
              WaFFLe thermal run) 0.576 W x WAY_LEAK 0.0484
  CORE_W      mean core power (all parts), same run
  MISS_S      canneal WaFFLe: low-frequency time per down/up pair 70.5 ns
              (one fetch from memory as the LLC sees it, densest app)
  DRAM_J      gem5 DRAMPower: (activate + precharge + read) energy per read
              burst, bodytrack WaFFLe
  PERF_CAP    allowed slowdown 1%: user choice (budget of stall time per bank
              and interval is PERF_CAP * INTERVAL_S, i.e. 16 cores over 16 banks)
  Z           2 standard deviations of the sampling error
"""
import math

CYCLE_S = 1 / 3e9
INTERVAL_S = 2_000_000 * CYCLE_S
WAY_LEAK_W = 0.576 * (1 - 0.6128) / 8
CORE_W = 5.56
MISS_S = 70.5e-9
DRAM_J = 20.5e-9
PERF_CAP = 0.01
Z = 2.0
WAY_LIMIT, ASSOC = 8, 16


def limit_misses():
    """Misses per bank and interval at which one way is worth keeping."""
    saved = WAY_LEAK_W * INTERVAL_S
    e_miss = CORE_W * MISS_S + DRAM_J
    return min(saved / e_miss, PERF_CAP * INTERVAL_S / MISS_S)


def decide(hits, off, scale, limit=None, z=Z, way_limit=WAY_LIMIT, assoc=ASSOC):
    """Commands of one interval: {bank: 'off' or 'on'}.
    hits: per bank the shadow counts of the interval per stack position
    (index assoc = not found). off: ways off per bank now (a way still being
    emptied counts). scale: sets per sampled set."""
    limit = limit_misses() if limit is None else limit
    commands = {}
    for bank, (h, k) in enumerate(zip(hits, off)):
        a = assoc - k
        if k < way_limit:
            c = h[a - 1]
            if scale * c + z * scale * math.sqrt(c) < limit:
                commands[bank] = 'off'
                continue
        if k > 0:
            c = h[a]
            if scale * c - z * scale * math.sqrt(c) > limit:
                commands[bank] = 'on'
    return commands


# ---- v2 (cb2), 2026-11-30, after the v1 runs (canneal -4.7 %, streamcluster -26 %)
# 1. Sampling error as a Poisson count: score bounds c + z^2/2 +- z sqrt(c + z^2/4)
#    (v1 used c +- z sqrt(c), which is 0 +- 0 for c = 0 and so shut ways on no data).
# 2. More data per decision: 128 sampled sets per bank (scale 8) and closing
#    reads the sum of the last WIN intervals against WIN times the limits.
# 3. Performance cap over all closed ways of a bank: a way may close only while
#    the hits of every closed position together stay below PERF_CAP of the
#    interval's time (v1 tested each way alone, so 8 ways could cost 8 x 1 %).
# 4. Slow to close, fast to open: if the last interval alone shows (lower bound)
#    that the next open position or the closed ways together cost more than the
#    limits, all closed ways of the bank turn on at once ('open'). v1 opened one
#    way per 2M cycles, and in streamcluster most extra misses came in the
#    intervals while the ways came back one by one (offline replay of the v1
#    shadow counts: extra misses per bank and interval 109 -> 17).
# The physical constants above are unchanged.
WIN = 4


def upper(c, z=Z):
    return c + z * z / 2 + z * math.sqrt(c + z * z / 4)


def lower(c, z=Z):
    return max(0.0, c + z * z / 2 - z * math.sqrt(c + z * z / 4))


def energy_limit():
    return WAY_LEAK_W * INTERVAL_S / (CORE_W * MISS_S + DRAM_J)


def perf_limit():
    return PERF_CAP * INTERVAL_S / MISS_S


def decide_v2(window, off, scale, z=Z, way_limit=WAY_LIMIT, assoc=ASSOC, e_lim=None, p_lim=None):
    """Commands of one interval: {bank: 'off', 'open'}. window: the shadow
    counts of the last intervals (oldest first, at most WIN, the newest is the
    interval just ended), each per bank and stack position; off: ways off per
    bank now; scale: sets per sampled set. 'open' turns on every closed way.
    e_lim, p_lim: other limits than the LLC's (l2_gate_policy.py)."""
    e_lim = energy_limit() if e_lim is None else e_lim
    p_lim = perf_limit() if p_lim is None else p_lim
    n = len(window)
    commands = {}
    for bank, k in enumerate(off):
        a = assoc - k
        last = window[-1][bank]
        if k > 0 and (scale * lower(last[a], z) > e_lim or scale * lower(sum(last[a:assoc]), z) > p_lim):
            commands[bank] = 'open'
            continue
        if k < way_limit:
            s = [sum(w[bank][p] for w in window) for p in range(assoc)]
            if (scale * upper(s[a - 1], z) < e_lim * n
                    and scale * upper(sum(s[a - 1:]), z) < p_lim * n):
                commands[bank] = 'off'
    return commands


def v2_checks():
    z0 = [0] * 17
    assert decide_v2([[z0]], [0], 8) == {0: 'off'}              # 8 x 4 = 32 < 45
    assert decide_v2([[z0]], [0], 32) == {}                     # 32 x 4 = 128 > 45: v1 shut this way
    assert decide_v2([[z0]] * 4, [0], 32) == {0: 'off'}         # 128 < 4 x 45
    h = [0] * 17; h[10] = 20
    assert decide_v2([[h]], [8], 8) == {0: 'open'}              # closed ways together: 8 x lower(20) = 103 > 94.6
    h = [0] * 17; h[8] = 2
    assert decide_v2([[h]], [7], 8) == {}                       # open way 8: 8 x upper(2) = 60 > 45, keep it
    h = [0] * 17; h[8] = 6
    assert decide_v2([[h]], [8], 8) == {}                                       # 8 x lower(6) = 22 < 45
    print('decide_v2 checks pass')


if __name__ == '__main__':
    print(f'way leak {WAY_LEAK_W * 1e3:.1f} mW, saved per interval {WAY_LEAK_W * INTERVAL_S * 1e6:.2f} uJ, '
          f'E_miss {(CORE_W * MISS_S + DRAM_J) * 1e9:.0f} nJ, '
          f'energy limit {WAY_LEAK_W * INTERVAL_S / (CORE_W * MISS_S + DRAM_J):.1f}, '
          f'performance limit {PERF_CAP * INTERVAL_S / MISS_S:.1f}, used {limit_misses():.1f} misses')
    h0 = [0] * 17
    assert decide([h0], [0], 32) == {0: 'off'}                       # no reuse at p = 15
    h = [0] * 17; h[15] = 1
    assert decide([h], [0], 32) == {}                                # 32 + 64 > 45
    h = [0] * 17; h[8] = 7
    assert decide([h], [8], 32) == {0: 'on'}                         # 224 - 169 > 45
    h = [0] * 17; h[8] = 6
    assert decide([h], [8], 32) == {}                                # 192 - 157 < 45
    assert decide([h0], [8], 32) == {}                               # at the way limit, no reuse
    print('decide checks pass')
    v2_checks()
