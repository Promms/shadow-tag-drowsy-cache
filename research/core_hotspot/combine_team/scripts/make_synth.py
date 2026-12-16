"""combine_team: synthetic cb-drowsy run for the plumbing check (no team files needed). Links an HF base run's files
and writes a waffle.json with the cb-drowsy keys the team branch's p2_thermal reads (problem2/p2_thermal.py
run/replay: ways_off, l2_ways_off, llc_sleeping, l2_sleeping, llc_wakes, l2_wakes; no fg), every record the same:
llc_sleeping = 16 x s way equivalents per bank, l2_sleeping = 8 x s per private L2, no gated ways, no wakes.
  python3 make_synth.py <base run dir> <out run dir> <s>"""
import json, gzip, os, sys
from pathlib import Path
src, dst, s = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3])
dst.mkdir(parents=True)
for f in src.iterdir():
    os.symlink(f.resolve(), dst / f.name)
with gzip.open(src / 'power.txt.gz', 'rt') as fh:
    n = sum('Begin' in l for l in fh)
z = [0] * 16
json.dump({'synthetic': True, 's': s, 'ways_off': [z] * n, 'l2_ways_off': [z] * n,
           'llc_sleeping': [[16 * s] * 16] * n, 'l2_sleeping': [[8 * s] * 16] * n,
           'llc_wakes': [z] * n, 'l2_wakes': [z] * n}, open(dst / 'waffle.json', 'w'))
print('records', n, 'waffle.json', dst / 'waffle.json')
