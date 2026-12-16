"""combine_team: L2L_10 floorplan x team cb-drowsy (drowsy LLC + private L2 lines), screening without gem5.

cb-drowsy is applied to an HF base run's average block power (c6_gating bound_base.json, lin.py baseline) as a cut of
the cache data-array leakage, the team's power model (origin/shadow-tag-drowsy-llc-l2 p2_thermal.interval_power):
    cut_llc_i = leak_llc_i x WAY_LEAK x 16   x (1 - TAG_SHARE)    x (1 - R) x s
    cut_l2_i  = leak_l2_i  x L2_WAY_LEAK x 8 x (1 - L2_TAG_SHARE) x (1 - R) x s
(team: l2_sleeping / llc_sleeping are way equivalents; one way slot is WAY_LEAK = (1 - 0.6128) / 8 of a bank's
leakage, L2_WAY_LEAK = (1 - 0.8002) / 4 of a private L2's; 16-way LLC bank, 8-way L2, s = sleeping share of the lines).
v1 (calib.json, combo.jsonl, 2026-12-16 first pass) left out WAY_LEAK x 16 and L2_WAY_LEAK x 8 (whole leakage cut);
v2 (calib_v2.json, combo_v2.jsonl) has them.
R = 0.48 / 1.12, s = sleeping share of the lines (same for every bank and L2; wake energy left out -> upper side).
The leakage slope of those blocks is scaled by the same factor (the cut follows the leakage with temperature).
s per app: chosen so that the chip power ratio (screening, team floorplan, stock r0.14, with leakage feedback) equals
the team's measured cb-drowsy / base chip power (results/P2_CB_DROWSY.md); clipped to [0, 1]. 'smax' = every line
asleep (s = 1).
Floorplans: team block model; S0 (exu sub-units, safe.py); L2L_10 (safe.py struct L2S, mmu 0.45, fpu 0.40, rf 0.15).

  python3 combo.py calib <out.json>          s per app
  python3 combo.py eval <calib.json> <out.jsonl>
"""
import copy, json, os, sys
from multiprocessing import Pool
from pathlib import Path
LB = Path(__file__).resolve().parents[2] / 'layout_bound' / 'scripts'
sys.path.insert(0, str(LB))
import lin, screen, safe

R = 0.48 / 1.12
TAG_SHARE = (48 - 6 - 10 + 4) / (48 - 6 - 10 + 4 + 512)
L2_TAG_SHARE = (48 - 6 - 9 + 4) / (48 - 6 - 9 + 4 + 512)
L2L_10 = {'mmu': 0.45, 'fpu': 0.40, 'rf': 0.15}
LLC_F = 16 * (1 - 0.6128) / 8      # team p2_thermal WAY_LEAK x assoc
L2_F = 8 * (1 - 0.8002) / 4        # team l2_gate_policy L2_WAY_LEAK x assoc
# team results/P2_CB_DROWSY.md: chip power base, cb-drowsy (W)
TEAM = {'bodytrack': (98.135, 92.938), 'streamcluster': (122.543, 118.064), 'fluidanimate': (84.38, 79.739),
        'freqmine': (132.745, 122.66), 'canneal': (54.463, 50.35), 'blackscholes': (112.67, 105.856),
        'dedup': (76.74, 73.972), 'swaptions': (131.6, 121.941)}


def drowsy(b, s):
    """(P0, base copy with scaled slopes, cut W) for sleeping share s."""
    P0 = dict(b.P); bb = copy.copy(b); bb.slope = dict(b.slope); cut = 0.0
    for i in range(16):
        for name, share in ((f'core{i}_l2', L2_F * (1 - L2_TAG_SHARE)), (f'llc{i}', LLC_F * (1 - TAG_SHARE))):
            leak = b.P[name] - b.dyn[name] if name.startswith('core') else min(b.P[name], lin.leak_tab(name, b.T0[name]))
            c = leak * share * (1 - R) * s
            P0[name] -= c; cut += c
            bb.slope[name] *= 1 - c / b.P[name] if not name.startswith('core') else 1 - c / leak
    return P0, bb, cut


def solve(b, spec, s):
    if s:
        P0, bb, _ = drowsy(b, s)
        return lin.steady(bb, spec, P0=P0)
    return lin.steady(b, spec)


def calib(app):
    path = [v for k, v in screen.baselines({'app': app, 'pol': 'base', 'bl': 'stock', 'r': '0.14'})][0]
    b = lin.Base(path)
    p0 = solve(b, {}, 0)['total_w']
    target = TEAM[app][1] / TEAM[app][0]
    lo, hi = 0.0, 1.0
    r1 = solve(b, {}, 1.0)['total_w'] / p0
    if r1 > target:
        return app, {'s': 1.0, 'ratio_s1': r1, 'target': target, 'clipped': True, 'p0': p0}
    for _ in range(14):
        m = (lo + hi) / 2
        if solve(b, {}, m)['total_w'] / p0 > target:
            lo = m
        else:
            hi = m
    return app, {'s': (lo + hi) / 2, 'ratio_s1': r1, 'target': target, 'clipped': False, 'p0': p0,
                 'cut_w': drowsy(b, (lo + hi) / 2)[2]}


def job(x):
    key, path, s_app = x
    b = lin.Base(path)
    pw = safe.piece_powers(b, 'area')
    specs = {'team': {}, 'S0': safe.spec('S0', pw, {}), 'L2L_10': safe.spec('L2S', pw, L2L_10)}
    out = dict(key, team_steady=b.d['steady_peak_k'])
    for tag, s in (('', 0), ('+D', s_app), ('+Dmax', 1.0)):
        for n, sp in specs.items():
            o = solve(b, sp, s)
            out[n + tag] = o['peak_k']; out[n + tag + '_blk'] = o['peak_block']; out[n + tag + '_w'] = o['total_w']
    return out


if __name__ == '__main__':
    mode = sys.argv[1]
    with Pool(int(os.environ.get('NJ', 16))) as pool:
        if mode == 'calib':
            json.dump(dict(pool.map(calib, list(TEAM))), open(sys.argv[2], 'w'), indent=1)
        else:
            cal = json.load(open(sys.argv[2]))
            J = [(k, p, cal[k['app']]['s']) for k, p in screen.baselines({'pol': 'base'})]
            with open(sys.argv[3], 'w') as f:
                for o in pool.imap(job, J):
                    f.write(json.dumps(o) + '\n'); f.flush()
                    print(o['app'], o['bl'], o['r'], round(o['L2L_10+D'] - o['team'], 2), flush=True)
