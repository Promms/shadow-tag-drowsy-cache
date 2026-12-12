"""Temperatures of a finished LoopPoint run with another heat-sink convection resistance
(the results in results/P2_BASE_WS_WAFFLE.md use r_convec 0.14 K/W).

    PYTHONPATH=. python3 problem2/rc_thermal.py RC RUN_DIR ENERGY_DIR ST_DIR TH_DIR

The run's own steady state, then the replay from it:
- dumps: every record of RUN_DIR/power.txt.gz except the last one (the record cut at the
  end marker), p2_thermal.run with at most 20 passes (tolerance 0.02 K) into ST_DIR;
- p2_thermal.replay of the same dumps from ST_DIR/start.steady into TH_DIR.
Only change to p2_thermal: thermal_config writes thermal.config as always and -r_convec is
then set to RC in that file. configs/power_thermal_p2.json is not changed (r_convec reaches
HotSpot through thermal.config alone). ENERGY_DIR is the event energy model
(python -m problem2.p2_energy build)."""
import gzip
import re
import sys
from pathlib import Path

from problem2 import p2_thermal as t

rc = sys.argv[1]
assert str(float(rc)) == rc, rc          # written as the config value would be
orig_cfg = t.thermal_config
written = []


def thermal_config(work, interval_s, ambient):
    orig_cfg(work, interval_s, ambient)
    f = Path(work) / 'thermal.config'
    text, n = re.subn(r'(?m)^(\s*-r_convec\s+)\S+', rf'\g<1>{rc}', f.read_text())
    assert n == 1
    f.write_text(text)
    written.append(str(work))


t.thermal_config = thermal_config
print(f'r_convec {rc}: -r_convec of the work folder\'s thermal.config set to {rc} after p2_thermal writes it '
      f'(configs/power_thermal_p2.json stays as it is)', flush=True)
run, E, st, th = sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5])
assert not st.exists() and not th.exists(), 'output exists'
with gzip.open(f'{run}/power.txt.gz', 'rt') as f:
    n = sum('Begin' in line for line in f)
dumps = t.dump_range(f'0-{n - 2}')
print(f'records {n}, dumps 0-{n - 2}', flush=True)
t.run(run, st, dumps, E, max_passes=20)
t.replay(run, th, dumps, E, st / 'start.steady')
for w in (st, th):
    line = re.search(r'(?m)^\s*-r_convec\s+\S+', (w / 'thermal.config').read_text()).group(0).split()
    print('thermal.config of', w.name, line)
    assert line[1] == rc
print('thermal_config calls:', len(written))
