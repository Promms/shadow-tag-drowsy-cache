"""combine_team: tables from combo.jsonl (combo.py eval). Δ in K vs the team block floorplan without drowsy ('team'),
and vs S0 (exu sub-units) for the sub-unit view. additivity = Δ(L2L_10+D) - (Δ(L2L_10) + Δ(team+D)).
python3 summ_combo.py <combo.jsonl> <calib.json> > table.md"""
import json, sys
from collections import defaultdict
rows = [json.loads(l) for l in open(sys.argv[1])]
cal = json.load(open(sys.argv[2]))
apps = sorted({r['app'] for r in rows})
def f(x): return f'{x:+.2f}'
print('| 기준 | n | D (team+D − team) | L2L_10 (− team) | L2L_10+D (− team) | 합 가정 (D + L2L_10) | 겹침 (결합 − 합) | D 상한 s=1 | L2L_10+D s=1 | S0 기준: L2L_10 − S0 | S0 기준: L2L_10+D − S0 |')
print('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
for bl in ('stock', 'corr'):
    for r in ('0.10', '0.14', '0.15'):
        g = [x for x in rows if x['bl'] == bl and x['r'] == r]
        m = lambda k: sum(k(x) for x in g) / len(g)
        d = m(lambda x: x['team+D'] - x['team']); l = m(lambda x: x['L2L_10'] - x['team']); c = m(lambda x: x['L2L_10+D'] - x['team'])
        print(f"| {bl} r{r} | {len(g)} | {f(d)} | {f(l)} | {f(c)} | {f(d + l)} | {f(c - d - l)} | {f(m(lambda x: x['team+Dmax'] - x['team']))} | "
              f"{f(m(lambda x: x['L2L_10+Dmax'] - x['team']))} | {f(m(lambda x: x['L2L_10'] - x['S0']))} | {f(m(lambda x: x['L2L_10+D'] - x['S0']))} |")
print()
for bl, r in (('stock', '0.14'), ('stock', '0.15'), ('corr', '0.14')):
    print(f'\n{bl} r{r}, 앱별 (K, team 대비; 괄호는 peak block)\n')
    print('| 앱 | s | team peak °C | D | L2L_10 | L2L_10+D | 겹침 |')
    print('| --- | ---: | ---: | ---: | ---: | ---: | ---: |')
    for x in rows:
        if x['bl'] != bl or x['r'] != r: continue
        d, l, c = x['team+D'] - x['team'], x['L2L_10'] - x['team'], x['L2L_10+D'] - x['team']
        print(f"| {x['app']} | {cal[x['app']]['s']:.2f} | {x['team'] - 273.15:.2f} ({x['team_blk']}) | {f(d)} ({x['team+D_blk']}) | {f(l)} ({x['L2L_10_blk']}) | {f(c)} ({x['L2L_10+D_blk']}) | {f(c - d - l)} |")
