"""Way gating of the private L2 caches: the cb2 rule (waffle_cb_policy.decide_v2)
with the numbers of the private L2, without gem5.

Each core's L2 (256 KiB, 8 ways x 512 sets) closes one more way when the hits
this loses cost less energy than the way leaks, and opens every closed way
when they cost more (decide_v2: same window, bounds and commands as the LLC
rule). Estimate of the lost hits: shadow tags of the L2 (L2GateController
shadow_sets), an LRU stack of the full 8 ways for the sampled sets, fed by the
requests that reach the L2 (the L1 misses).

A hit lost in the L2 is served by the LLC (the LLC holds every block of the
private caches), so its cost is one LLC access instead of one L2 access:
  E_hit = CORE_W * L2_MISS_S + LLC_READ_J
  energy limit = L2_LEAK_W * L2_WAY_LEAK * INTERVAL_S / E_hit      (lost hits)
  perf limit   = PERF_CAP * INTERVAL_S / L2_MISS_S                 (lost hits)
both per core and interval (2M cycles), as the LLC rule has them per bank.

Inputs (2026-12-05):
  L2_WAY_LEAK   McPAT at 340 K, base input with the L2 at W ways x 512 sets
                (p2check/units/l2_way_leak): 8 ways 0.23016 W, 4 ways
                0.18417 W (0.8002), 2 ways 0.15526 W. The line through 8 and 4
                is 5.0 % of the 8-way leakage per way; at 2 ways it gives
                0.16117 W (3.8 % above McPAT).
  L2_LEAK_W     L2 leakage at 68.07 C, the mean L2 temperature of the
                bodytrack waffle LoopPoint run (leakage table, linear between
                340 K and 350 K)
  L2_MISS_S     latency of the LLC minus that of the L2 on our platform
                (mesi_three_level_mesh.py: L2 11 cycles, LLC 31 + 4 per hop;
                mean distance to a bank in the 4x4 mesh 2.5 hops): 30 cycles,
                all of it counted as stall of the core (upper bound)
  LLC_READ_J    McPAT energy of one LLC read (plan, 2026-12-01)
  L2_WAY_LIMIT  4: the open ways (128 KiB) still hold as much as the L1I and
                L1D together (2 x 64 KiB), whose blocks the L2 must contain
  CORE_W, PERF_CAP, Z, WIN: as the LLC rule. PERF_CAP applies to the L2 on its
                own, next to the LLC's.
"""
from problem2.waffle_cb_policy import CORE_W, CYCLE_S, INTERVAL_S, PERF_CAP, decide_v2

L2_ASSOC, L2_SETS, L2_WAY_LIMIT = 8, 512, 4
L2_WAY_LEAK = (1 - 0.8002) / 4
L2_LEAK_W = 0.2418
L2_MISS_S = (31 + 4 * 2.5 - 11) * CYCLE_S
LLC_READ_J = 0.367e-9


def l2_energy_limit():
    return L2_LEAK_W * L2_WAY_LEAK * INTERVAL_S / (CORE_W * L2_MISS_S + LLC_READ_J)


def l2_perf_limit():
    return PERF_CAP * INTERVAL_S / L2_MISS_S


def decide_l2(window, off, scale):
    """Commands of one interval: {core: 'off', 'open'}. window: the L2 shadow
    counts of the last intervals (as decide_v2, 9 numbers per core); off: ways
    off per L2 now; scale: sets per sampled set."""
    return decide_v2(window, off, scale, way_limit=L2_WAY_LIMIT, assoc=L2_ASSOC,
                     e_lim=l2_energy_limit(), p_lim=l2_perf_limit())


if __name__ == '__main__':
    print(f'L2 way leak {L2_LEAK_W * L2_WAY_LEAK * 1e3:.2f} mW, lost hit {(CORE_W * L2_MISS_S + LLC_READ_J) * 1e9:.1f} nJ, '
          f'energy limit {l2_energy_limit():.1f}, performance limit {l2_perf_limit():.1f} lost hits per core and interval')
    z0 = [0] * 9
    assert decide_l2([[z0]], [0], 8) == {0: 'off'}                # 8 x upper(0) = 32 < 144
    h = [0] * 9; h[7] = 40
    assert decide_l2([[h]], [0], 8) == {}                         # 8 x upper(40) = 438 > 144: keep way 7
    assert decide_l2([[z0]], [4], 8) == {}                        # at the way limit
    h = [0] * 9; h[4] = 40
    assert decide_l2([[h]], [4], 8) == {0: 'open'}                # 8 x lower(40) = 235 > 144
    h = [0] * 9; h[5] = 150
    assert decide_l2([[h]], [4], 8) == {0: 'open'}                # closed ways together: 8 x lower(150) > 667
    assert decide_l2([[z0]] * 4, [3], 8) == {0: 'off'}
    h = [0] * 9; h[7] = 5
    assert decide_l2([[h]], [0], 8) == {0: 'off'}                 # 8 x upper(5) = 95 < 144
    print('decide_l2 checks pass')
