"""Full-loop results of the sub-unit designs (L2S_10 and its reference S0_00) -> table_safe_full.md, safe_full.json.
  python3 make_safe_full.py <PC1 layout_bound dir> <repo layout_bound dir>
Peaks are taken over the split pieces (raw HotSpot files; bound json steady_piece_peak_k), not over the block means:
own = own steady state; win = time mean of the per-record piece peak over the first 1000 records (base policy: the run's
transient from its own steady state, intervals.ttrace; WaFFLe: window.ttrace, from the same layout's base-policy steady
state). Team baseline: c6_gating base runs (block floorplan).
dS = L2S_10 - S0_00 (both sub-unit floorplans), dT = L2S_10 - team block baseline."""
import json, sys, collections
from pathlib import Path
P, O = Path(sys.argv[1]), Path(sys.argv[2])
C6 = P.parent / 'c6_gating/work'
APPS = 'blackscholes bodytrack canneal dedup fluidanimate freqmine streamcluster swaptions'.split()


def win_raw(f, n=1000):
    lines = [l.split() for l in Path(f).read_text().splitlines() if l.strip()]
    rows = [max(float(x) for x in r) for r in lines[1:n + 1]]
    return sum(rows) / len(rows)


def get(app, pol, bl, r, tag):
    w = P / f'work/{app}_{pol}/{bl}_r{r}/{tag}'; j = w / f'bound_{tag}.json'
    if not j.exists(): return None
    d = json.load(open(j))
    if not d['converged']: return None
    return {'own': d['steady_piece_peak_k'], 'block': d['steady_piece_peak_block'],
            'win': win_raw(w / ('window.ttrace' if pol == 'waffle' else 'intervals.ttrace'))}


def team(app, pol, bl, r):
    j = C6 / f'{app}_{pol}/{bl}_r{r}/base/bound_base.json'
    if not j.exists(): return None
    d = json.load(open(j))
    if not d['converged']: return None
    w = d['window']['closed']['mean_peak_k'] if pol == 'waffle' else sum(d['tr_rec_peak_k'][:1000]) / len(d['tr_rec_peak_k'][:1000])
    return {'own': d['steady_peak_k'], 'win': w, 'block': d['steady_peak_block']}


R = []
for app in APPS:
    for pol in ('base', 'waffle'):
        for bl in ('corr', 'stock'):
            for r in ('0.14', '0.10', '0.15'):
                x, s, t = get(app, pol, bl, r, 'L2S_10'), get(app, pol, bl, r, 'S0_00'), team(app, pol, bl, r)
                if x and s and t:
                    R.append(dict(app=app, pol=pol, bl=bl, r=r, dS=x['own'] - s['own'], dSw=x['win'] - s['win'],
                                  dT=x['own'] - t['own'], dTw=x['win'] - t['win'], S0mT=s['own'] - t['own'],
                                  block=x['block'], block_S0=s['block'], block_team=t['block']))
json.dump(R, open(O / 'safe_full.json', 'w'), indent=0)
G = collections.defaultdict(list)
for x in R: G[(x['pol'], x['bl'], x['r'])].append(x)
m = lambda xs, k: sum(x[k] for x in xs) / len(xs)
L = ['# L2S_10 전체 loop (sub-unit floorplan)', '', __doc__.split('\n', 2)[2].strip(), '',
     '| 정책 | 회계 | r | n | dS own | dS 창 | dT own | dT 창 | S0−team own | dS own 앱별 최소 / 최대 |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
for k in sorted(G):
    xs = G[k]
    L.append(f"| {k[0]} | {k[1]} | {k[2]} | {len(xs)} | {m(xs, 'dS'):+.2f} | {m(xs, 'dSw'):+.2f} | {m(xs, 'dT'):+.2f} | {m(xs, 'dTw'):+.2f} | {m(xs, 'S0mT'):+.2f} | "
             f"{min(x['dS'] for x in xs):+.2f} / {max(x['dS'] for x in xs):+.2f} |")
L += ['', '## 앱별 (base 정책, corr r0.14 / stock r0.15): dS own, dT own, 열점 블록 (S0 → L2S_10)', '', '| 앱 | corr r0.14 dS / dT | 열점 | stock r0.15 dS / dT | 열점 |', '| --- | --- | --- | --- | --- |']
for a in APPS:
    c = [x for x in R if (x['app'], x['pol'], x['bl'], x['r']) == (a, 'base', 'corr', '0.14')]
    s = [x for x in R if (x['app'], x['pol'], x['bl'], x['r']) == (a, 'base', 'stock', '0.15')]
    f = lambda q: (f"{q[0]['dS']:+.2f} / {q[0]['dT']:+.2f}", f"{q[0]['block_S0']} → {q[0]['block']}") if q else ('–', '–')
    L.append(f'| {a} | {f(c)[0]} | {f(c)[1]} | {f(s)[0]} | {f(s)[1]} |')
(O / 'table_safe_full.md').write_text('\n'.join(L) + '\n', encoding='utf8'); print('\n'.join(L))
