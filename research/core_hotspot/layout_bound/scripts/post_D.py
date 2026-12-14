"""Delay sensitivity runs (run_D.sh) -> table_delay.md, delay.json.
  python3 post_D.py <PC1 layout_bound dir> <repo layout_bound dir>
Finished runs (rc=0): ROI cycles (ticks / 333, same markers = same work) vs the HF base run.
Unfinished runs (stopped early, e.g. canneal): fixed-cycle window = the first N complete 100k-cycle records of both runs;
slowdown = base instructions / run instructions - 1 over that window (commitStats0.numInsts, 16 cores). This mixes in
thread-phase noise (c6_gating 4) and is marked as a window value.
all = load/store FU latency +1 (lsu, mmu TLB, L2 strip on the load path), iewToCommitDelay +1 (ROB), issueToExecuteDelay
+1 (RF read), Garnet router latency 2 (router). alus2 = 2 of 4 int ALUs +1 cycle (two-cluster bypass estimate, CL).
"""
import gzip, json, sys, subprocess
from pathlib import Path
P, O = Path(sys.argv[1]), Path(sys.argv[2])
HF = P.parent / 'rconv_sweep/stage'


def cyc(f):
    e = {x['event']: x['sim_tick'] for x in json.load(open(f))}
    return (e['marker_end'] - e['warmup_end']) // 333


def insts(f, n):
    """per-record total committed instructions of the first n records"""
    out = subprocess.run(f"zcat -f '{f}' | grep -E 'Begin Simulation|commitStats0.numInsts '", shell=True, capture_output=True, text=True).stdout
    recs, cur = [], None
    for l in out.splitlines():
        if 'Begin' in l:
            if cur is not None: recs.append(cur)
            if len(recs) >= n: break
            cur = 0.0
        else:
            cur += float(l.split()[1])
    return recs[:n]


R = {}
for log in sorted((P / 'runs_D').glob('*.log')):
    app, tag = log.stem.split('_', 1); run = P / 'runs_D' / log.stem
    x = {'app': app, 'tag': tag}
    if 'rc=0' in log.read_text(errors='ignore'):
        c, b = cyc(run / 'phases.json'), cyc(HF / f'{app}_base/phases.json')
        x.update(kind='full', cycles=c, cycles_base=b, d_pct=100 * (c / b - 1))
    elif (run / 'power.txt.gz').exists():
        n = int(subprocess.run(f"zcat -f '{run}/power.txt.gz' 2>/dev/null | grep -c Begin", shell=True, capture_output=True, text=True).stdout) - 1
        if n < 10: continue
        a, b = insts(run / 'power.txt.gz', n), insts(HF / f'{app}_base/power.txt.gz', n)
        n = min(len(a), len(b)); a, b = a[:n], b[:n]          # the base run may have fewer records than the run
        x.update(kind=f'window {n} records', records=n, d_pct=100 * (sum(b) / sum(a) - 1))
    else:
        continue
    R[log.stem] = x
json.dump(R, open(O / 'delay.json', 'w'), indent=1)
L = ['# 지연 민감도 (gem5, GDVFS 없음, HF base 대비)', '', __doc__.split('\n', 2)[2].strip(), '', '| run | 종류 | 시간 증가 % |', '| --- | --- | --- |']
for k, x in R.items():
    L.append(f"| {k} | {x['kind']} | {x['d_pct']:+.2f} |")
(O / 'table_delay.md').write_text('\n'.join(L) + '\n', encoding='utf8'); print('\n'.join(L))
