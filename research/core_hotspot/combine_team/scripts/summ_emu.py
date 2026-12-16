"""combine_team: GDVFS emulation table. team, team+D: combine_team/emu/<app>_team_s<s>/emu.json (last iteration).
L2L_10 (s 0): layout_bound/emu/<app>_gdvfs_gen_L2L_10_<app>_stock/emu.json (same code and inputs; first iterations of
this run's copy matched). L2L_10+D: emu.json if finished, else the log (logs/emu_<app>_gen_L2L_10_<app>_stock_<s>.log):
mean of its last two iterations (n = iterations).
Converted gain: owner's gem5 L2L_10 gain per point of emulated low-time drop (layout_bound table_gem5_L2L_10.md),
k = gain_L2L_10 / (low_team - low_L2L_10); estimate = k x (low_team - low_X).
python3 summ_emu.py <p2check dir> <calib.json> [v2] > table_emu.md   (v2: emu_v2/, logs_v2/)"""
import json, sys
from pathlib import Path
P = Path(sys.argv[1]); cal = json.load(open(sys.argv[2])); E = P / 'combine_team'
V = '_v2' if len(sys.argv) > 3 and sys.argv[3] == 'v2' else ''
GAIN = {'swaptions': 1.61, 'blackscholes': 1.42, 'freqmine': 2.15, 'bodytrack': 2.34, 'streamcluster': -0.22}
def hist(p): return json.load(open(p))['history']
def log_hist(p):
    return [json.loads(l.split(' ', 2)[2]) for l in open(p) if '{' in l]
print('| 앱 | s | 낮은 동작점 %: team / team+D / L2L_10 / L2L_10+D (n) | 감소 %p: D / L2L_10 / L2L_10+D | stretch_mean %: team / team+D / L2L_10 / L2L_10+D | k (%/%p) | 환산 이득 % (team 대비): D / L2L_10 / L2L_10+D | L2L_10+D vs team+D % |')
print('| --- | ---: | --- | --- | --- | ---: | --- | ---: |')
acc = []
for a in GAIN:
    s = cal[a]['s']
    t0 = hist(E / f'emu/{a}_team_s0.000/emu.json')[-1]
    ft = E / f'emu{V}/{a}_team_s{s:.3f}/emu.json'
    td = (hist(ft) if ft.exists() else log_hist(E / f'logs{V}/emu_{a}_team_{s}.log'))[-1]
    l0 = hist(P / f'layout_bound/emu/{a}_gdvfs_gen_L2L_10_{a}_stock/emu.json')[-1]
    f = E / f'emu{V}/{a}_gen_L2L_10_{a}_stock_s{s:.3f}/emu.json'
    hd = hist(f) if f.exists() else log_hist(E / f'logs{V}/emu_{a}_gen_L2L_10_{a}_stock_{s}.log')
    if len(hd) < 2:
        print(f'| {a} | {s:.2f} | 반복 {len(hd)} | | | | | |'); continue
    ld = {k: (hd[-1][k] + hd[-2][k]) / 2 for k in ('low_pct', 'stretch_mean_pct')}
    lo = [t0['low_pct'], td['low_pct'], l0['low_pct'], ld['low_pct']]
    st = [t0['stretch_mean_pct'], td['stretch_mean_pct'], l0['stretch_mean_pct'], ld['stretch_mean_pct']]
    k = GAIN[a] / (lo[0] - lo[2])
    dr = [lo[0] - x for x in lo[1:]]; g = [k * x for x in dr]; gd = k * (lo[1] - lo[3])
    if a != 'streamcluster': acc.append(g + [gd])
    print(f"| {a} | {s:.2f} | {lo[0]:.1f} / {lo[1]:.1f} / {lo[2]:.1f} / {lo[3]:.1f} ({len(hd)}) | {' / '.join(f'{x:.1f}' for x in dr)} | "
          f"{' / '.join(f'{x:.2f}' for x in st)} | {k:.3f} | {' / '.join(f'{x:+.2f}' for x in g)} | {gd:+.2f} |")
if acc:
    m = [sum(c) / len(acc) for c in zip(*acc)]
    print(f"| 평균 ({len(acc)}앱, streamcluster 제외) | | | | | | {' / '.join(f'{x:+.2f}' for x in m[:3])} | {m[3]:+.2f} |")
