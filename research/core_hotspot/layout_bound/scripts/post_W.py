"""Wire-delay sensitivity runs (run_W.sh) -> table_wire.md, wire.json.
  python3 post_W.py <PC1 layout_bound dir> <repo layout_bound dir>
cycles = ROI ticks / 333 (same markers = same work); change vs the HF base run (team binary behaviour, same options).
alu1 = IntAlu latency +1 cycle (bypass of a spread int ALU cluster), ld1 = load FU latency +1 (load-to-use of a spread lsu).
"""
import json, sys
from pathlib import Path
P, O = Path(sys.argv[1]), Path(sys.argv[2])
HF = P.parent / 'rconv_sweep/stage'
APPS = ['swaptions', 'blackscholes', 'freqmine', 'bodytrack']


def cyc(f):
    e = {x['event']: x['sim_tick'] for x in json.load(open(f))}
    return (e['marker_end'] - e['warmup_end']) // 333


R = {}
for a in APPS:
    x = {'cycles_hf_base': cyc(HF / f'{a}_base/phases.json')}
    for t in ('alu1', 'ld1'):
        log = P / f'runs_W/{a}_{t}.log'
        if log.exists() and 'rc=0' in log.read_text(errors='ignore'):
            c = cyc(P / f'runs_W/{a}_{t}/phases.json'); x[t] = {'cycles': c, 'd_pct': 100 * (c / x['cycles_hf_base'] - 1)}
    R[a] = x
json.dump(R, open(O / 'wire.json', 'w'), indent=1)
L = ['# 배선 지연 민감도 (1a 비용의 상한 쪽, gem5, GDVFS 없음)', '', __doc__.split('\n', 2)[2].strip(), '',
     '| 앱 | IntAlu +1: cycles % | load +1: cycles % |', '| --- | --- | --- |']
for a, x in R.items():
    f = lambda t: f"{x[t]['d_pct']:+.2f}" if t in x else '진행 중'
    L.append(f'| {a} | {f("alu1")} | {f("ld1")} |')
done = [x for x in R.values() if 'alu1' in x and 'ld1' in x]
if done:
    L.append(f"| 평균 ({len(done)}앱) | {sum(x['alu1']['d_pct'] for x in done) / len(done):+.2f} | {sum(x['ld1']['d_pct'] for x in done) / len(done):+.2f} |")
(O / 'table_wire.md').write_text('\n'.join(L) + '\n', encoding='utf8'); print('\n'.join(L))
