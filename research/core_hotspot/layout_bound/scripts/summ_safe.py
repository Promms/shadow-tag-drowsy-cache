"""safe.py eval -> table_safe.md, safe_summary.json.  python3 summ_safe.py <eval.jsonl> <repo layout_bound dir>
Columns: dS = design peak - S0 reference peak (sub-unit floorplan, bus 'area' / 'fu');
dT = design peak - team block baseline peak (sub-unit design vs the team's block model, bus 'area');
blk = block-model version of the design (exu grows uniformly by the added exu-piece area) - team block baseline."""
import json, sys, collections
from pathlib import Path
rows = [json.loads(l) for l in open(sys.argv[1])]
O = Path(sys.argv[2])
G = collections.defaultdict(dict)
for r in rows:
    G[(r['app'], r['pol'], r['bl'], r['r'], r['bus'])][r['design']] = r
designs = sorted({r['design'] for r in rows if r['design'] != 'S0ref'}, key=lambda d: (d.split('_')[0], d))
mean = lambda x: sum(x) / len(x) if x else float('nan')
S = {}
L = ['# bypass-safe 면적 배분과 구조 변경 (screening, 자기 정상 상태)', '', __doc__.split('\n', 1)[1].strip(), '',
     '이름: <구조>_<추가 mm²×10>. 구조 S0 = 루프 묶음(int ALU, IQ, complex ALU)을 붙여 둔 기준 순서, CL = int ALU·IQ 두 cluster, SW = RF·ROB 반쪽으로 루프 묶음을 감쌈, L2S = L2 절반을 lsu 행과 exu 행 사이에. 배분은 `variants/safe_designs.json`.', '']
for pol in ('base', 'waffle'):
    for bl in ('corr', 'stock'):
        L += [f'## {pol} 정책, {bl}', '', '| 설계 | r0.14 dS area / fu | r0.10 dS | r0.15 dS | r0.14 dT | r0.14 blk | r0.10 blk | r0.15 blk | dS r0.14 앱별 최소 / 최대 |', '| --- |' + ' --- |' * 8]
        for d in designs:
            c = {}
            for r in ('0.14', '0.10', '0.15'):
                ds = [G[k][d]['peak'] - G[k]['S0ref']['peak'] for k in G if k[1:] == (pol, bl, r, 'area')]
                dsf = [G[k][d]['peak'] - G[k]['S0ref']['peak'] for k in G if k[1:] == (pol, bl, r, 'fu')]
                dt = [G[k][d]['peak'] - G[k][d]['team'] for k in G if k[1:] == (pol, bl, r, 'area')]
                bk = [G[k][d]['peak'] - G[k][d]['team'] for k in G if k[1:] == (pol, bl, r, 'block') and d in G[k]]
                c[r] = dict(dS=mean(ds), dSfu=mean(dsf), dT=mean(dt), blk=mean(bk), n=len(ds), mn=min(ds) if ds else 0, mx=max(ds) if ds else 0)
            S[f'{d}|{pol}|{bl}'] = c
            L.append(f"| {d} | {c['0.14']['dS']:+.2f} / {c['0.14']['dSfu']:+.2f} | {c['0.10']['dS']:+.2f} | {c['0.15']['dS']:+.2f} [{c['0.15']['n']}] | {c['0.14']['dT']:+.2f} | "
                     f"{c['0.14']['blk']:+.2f} | {c['0.10']['blk']:+.2f} | {c['0.15']['blk']:+.2f} | {c['0.14']['mn']:+.2f} / {c['0.14']['mx']:+.2f} |")
        L.append('')
apps = sorted({k[0] for k in G})
L += ['## 앱별 dS (corr r0.14 base, bus area) / 열점 블록', '', '| 앱 | ' + ' | '.join(designs) + ' |', '| --- |' + ' --- |' * len(designs)]
for a in apps:
    k = (a, 'base', 'corr', '0.14', 'area')
    L.append(f'| {a} | ' + ' | '.join(f"{G[k][d]['peak'] - G[k]['S0ref']['peak']:+.2f} {G[k][d]['block'].split('_', 1)[-1]}" for d in designs) + ' |')
(O / 'table_safe.md').write_text('\n'.join(L) + '\n', encoding='utf8')
json.dump(S, open(O / 'safe_summary.json', 'w'), indent=0)
print('\n'.join(L[:40]))
