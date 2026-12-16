"""combine_team: tables from the team-protocol replays (replay_team.py summary.json).
  python3 summ_replay.py <replay dir> <team code dir> [combo_v2.jsonl]
Cells: <app>_<pol>_<layout>, pol in {base, cb-drowsy}, layout in {team, L2L_10}. Temperatures in C.
  mean = time mean of the area-weighted chip mean (rp_mean), peak = max over records of the hottest piece (rp_peak;
  sub-unit pieces on L2L_10), peak_blk = the same on team blocks (pieces collapsed, rp_peak_block).
Check against the team's table (team code results/p2_cb_drowsy.csv): the team-floorplan cells should give the
team's 평균 온도 / 최고 온도 / 칩 전력. With combo_v2.jsonl: base L2L_10 - team own steady-state peak (replay full
loop) against the layout_bound screening (combo.py, stock r0.14, same HF base runs)."""
import csv, json, re, sys
from pathlib import Path
R, CODE = Path(sys.argv[1]), Path(sys.argv[2])
APPS = 'blackscholes bodytrack canneal dedup fluidanimate freqmine streamcluster swaptions'.split()
POLS, LAYS = ('base', 'cb-drowsy'), ('team', 'L2L_10')
num = lambda s: float(re.match(r'\s*([-+0-9.]+)', s).group(1))
team = {}
for row in csv.reader(open(CODE / 'results/p2_cb_drowsy.csv', encoding='utf-8-sig')):
    if row[0] in APPS:
        team[(row[0], row[1])] = {'power': num(row[3]), 'mean': num(row[5]), 'peak': num(row[6])}
S = {}
for a in APPS:
    for p in POLS:
        for l in LAYS:
            f = R / f'{a}_{p}_{l}' / 'summary.json'
            if f.exists():
                S[(a, p, l)] = json.load(open(f))
f2 = lambda x: f'{x:+.2f}'

print('## 검증: team floorplan replay − 팀 표 (results/p2_cb_drowsy.csv)\n')
print('| 앱 | 실행 | 평균 °C: replay / 팀 (차) | 최고 °C: replay / 팀 (차) | 칩 W: replay / 팀 (차) | passes | 열점 |')
print('| --- | --- | --- | --- | --- | ---: | --- |')
for a in APPS:
    for p in POLS:
        s, t = S.get((a, p, 'team')), team.get((a, p))
        if not s or not t:
            continue
        print(f"| {a} | {p} | {s['rp_mean']:.2f} / {t['mean']:.2f} ({f2(s['rp_mean'] - t['mean'])}) | "
              f"{s['rp_peak']:.2f} / {t['peak']:.2f} ({f2(s['rp_peak'] - t['peak'])}) | "
              f"{s['power_w']:.3f} / {t['power']:.3f} ({f2(s['power_w'] - t['power'])}) | {s['passes']} | {s['rp_peak_piece']} |")

if len(sys.argv) > 3:
    scr = {r['app']: r for r in map(json.loads, open(sys.argv[3])) if r['bl'] == 'stock' and r['r'] == '0.14'}
    print('\n## 검증: L2L_10 (base) 자기 정상 상태 peak Δ, replay 전체 loop vs layout_bound screening (stock r0.14), K\n')
    print('| 앱 | replay st: team / L2L_10 °C | replay Δ | screening Δ | 차 |')
    print('| --- | --- | ---: | ---: | ---: |')
    for a in APPS:
        t, l = S.get((a, 'base', 'team')), S.get((a, 'base', 'L2L_10'))
        if t and l and a in scr:
            d, sd = l['st_peak'] - t['st_peak'], scr[a]['L2L_10'] - scr[a]['team']
            print(f"| {a} | {t['st_peak']:.2f} / {l['st_peak']:.2f} | {f2(d)} | {f2(sd)} | {f2(d - sd)} |")

for key, name in (('rp_peak', '최고 온도 (하위 유닛 조각 기준)'), ('rp_mean', '평균 온도 (면적 평균)'), ('rp_peak_block', '최고 온도 (팀 블록으로 읽음)')):
    print(f'\n## {name}, °C. Δ는 K\n')
    print('| 앱 | base·team | base·L2L_10 | cb-drowsy·team | cb-drowsy·L2L_10 | L2L_10 (base 위) | cb-drowsy (team 위) | 결합 − base·team | L2L_10 몫 (cb-drowsy 위) |')
    print('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |')
    acc = []
    for a in APPS:
        c = [S.get((a, p, l)) for p in POLS for l in LAYS]
        if not all(c):
            print(f"| {a} | {' | '.join(f'{x[key]:.2f}' if x else '–' for x in c)} | | | | |"); continue
        v = [x[key] for x in c]
        d = [v[1] - v[0], v[2] - v[0], v[3] - v[0], v[3] - v[2]]
        acc.append(v + d)
        print(f"| {a} | {' | '.join(f'{x:.2f}' for x in v)} | {' | '.join(f2(x) for x in d)} |")
    if acc:
        m = [sum(col) / len(acc) for col in zip(*acc)]
        print(f"| 평균 ({len(acc)}앱) | {' | '.join(f'{x:.2f}' for x in m[:4])} | {' | '.join(f2(x) for x in m[4:])} |")
