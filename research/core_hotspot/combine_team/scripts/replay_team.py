"""combine_team: the team's temperature of a finished LoopPoint run (problem2/rc_thermal.py of the team branch), on the
team floorplan or on a layout_bound floorplan (layout.install), with the per-piece temperatures kept.

  python3 replay_team.py --code TEAM_CODE --run RUN_DIR --energy ENERGY_DIR --out OUT [--rc 0.14]
                         [--layout SPEC.json] [--inputs INPUTS_DIR]

TEAM_CODE: a copy of the team branch tree (git archive of origin/shadow-tag-drowsy-llc-l2, e65c139), so that
p2_thermal takes the drowsy / private-L2 gating / line gating powers from RUN_DIR/waffle.json as the team did.
Same steps as rc_thermal.py: thermal.config with -r_convec RC; p2_thermal.run over dumps 0..n-2 (n = records in
power.txt.gz; the last record ends at the end marker and is left out), at most 20 passes, 0.02 K -> OUT/st;
p2_thermal.replay from OUT/st/start.steady -> OUT/th.
--layout: layout_bound spec (e.g. layouts/gen/L2L_10_<app>_stock.json); layout.install makes p2_thermal write the
layout's pieces to chip.flp / ptrace and read block temperatures back as the power-share-weighted mean of the pieces
(as p2_fs.py --layout and emu_layout.py). Without it the team floorplan is used unchanged.
--inputs: per-record McPAT inputs (dump<i>/mcpat.xml, normalized.json) shared by every layout of one run; made here
when missing, one record at a time (rconv_sweep/scripts/lazy.py, same files as p2_energy.interval_inputs).

OUT/summary.json (temperatures in C):
  st_peak, st_mean       own steady state (OUT/st/start.steady): hottest piece, area-weighted mean of all pieces
  rp_peak, rp_peak_piece max over replay records of the hottest piece (and its name)
  rp_peak_block          same on the team blocks (collapsed pieces; = rp_peak on the team floorplan)
  rp_mean                time mean over replay records of the area-weighted mean of all pieces
  rp_mean_block          same with the team blocks' own areas (team floorplan block areas)
  power_w                time mean of the chip power in the replay; records, interval_s
"""
import argparse, gzip, json, os, re, shutil, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--code', required=True); ap.add_argument('--run', required=True); ap.add_argument('--energy', required=True)
ap.add_argument('--out', required=True); ap.add_argument('--rc', default='0.14'); ap.add_argument('--layout')
ap.add_argument('--inputs')
a = ap.parse_args()
assert str(float(a.rc)) == a.rc, a.rc
HERE = Path(__file__).resolve().parent
TOOLS = Path.home() / 'projects/swe3021-toolchain'
sys.path.insert(0, str(Path(a.code).resolve()))
sys.path.insert(1, str(TOOLS / 'p2check/rconv_sweep/scripts'))
sys.path.insert(2, str(HERE.parents[1] / 'layout_bound' / 'scripts'))
from problem2 import p2_thermal as t
assert hasattr(t, 'DROWSY_R'), 'TEAM_CODE is not the cb-drowsy branch (p2_thermal has no DROWSY_R)'
import lazy

run, E, out = Path(a.run), Path(a.energy), Path(a.out)
st, th = out / 'st', out / 'th'
assert not st.exists() and not th.exists(), f'output exists: {out}'
out.mkdir(parents=True, exist_ok=True)

# rc_thermal.py: -r_convec RC in each work folder's thermal.config
orig_cfg = t.thermal_config
def thermal_config(work, interval_s, ambient):
    orig_cfg(work, interval_s, ambient)
    f = Path(work) / 'thermal.config'
    text, n = re.subn(r'(?m)^(\s*-r_convec\s+)\S+', rf'\g<1>{a.rc}', f.read_text())
    assert n == 1
    f.write_text(text)
t.thermal_config = thermal_config

# shared per-record inputs (streamed, one record in memory)
with gzip.open(run / 'power.txt.gz', 'rt') as f:
    n = sum('Begin' in line for line in f)
dumps = t.dump_range(f'0-{n - 2}')
if a.inputs:
    I = Path(a.inputs)
    lazy.make_inputs(run, I, dumps)
    for w in (st, th):
        w.mkdir(parents=True)
        os.symlink(I.resolve(), w / 'inputs')
lazy.install()

raw_ttrace, raw_temps = t.read_ttrace, t.read_temperatures
if a.layout:
    import layout as LAY
    LAY.install(t, LAY.load_spec(a.layout))

def flp(work):
    rows = [l.split() for l in (Path(work) / 'chip.flp').read_text().splitlines() if l.strip() and not l.startswith('#')]
    return {r[0]: float(r[1]) * float(r[2]) for r in rows}

LOG = []
inst_ttrace = t.read_ttrace
def read_ttrace(path, names):
    if Path(path).name == 'step.ttrace':
        LOG.append(raw_ttrace(path, list(flp(Path(path).parent)))[-1])
    return inst_ttrace(path, names)
t.read_ttrace = read_ttrace

t.run(run, st, dumps, E, max_passes=20)
t.replay(run, th, dumps, E, st / 'start.steady')
for w in (st, th):
    line = re.search(r'(?m)^\s*-r_convec\s+\S+', (w / 'thermal.config').read_text()).group(0).split()
    assert line[1] == a.rc, line

area = flp(th)
tot = sum(area.values())
amean = lambda T: sum(T[k] * area[k] for k in area) / tot
s0 = raw_temps(st / 'start.steady', list(area))
J = json.load(open(th / 'thermal.json'))
assert len(LOG) == len(J['temperature_k']) == len(dumps), (len(LOG), len(J['temperature_k']), len(dumps))
blocks = J['blocks']
# team block areas: T.floorplan still returns the team blocks under layout.install
team_area = {b['name']: b['width_m'] * b['height_m'] for b in t.floorplan(json.load(open(E / 'leakage' / 'leakage.json'))['area_mm2'])}
ta = sum(team_area.values())
pk = max(range(len(LOG)), key=lambda i: max(LOG[i].values()))
C = lambda k: k - 273.15
summary = {
    'run': str(run), 'layout': a.layout or 'team', 'rc': float(a.rc), 'code': str(a.code), 'records': len(dumps),
    'interval_s': json.load(open(st / 'thermal.json'))['interval_s'], 'passes': len(json.load(open(st / 'thermal.json'))['passes']),
    'st_peak': C(max(s0.values())), 'st_peak_piece': max(s0, key=s0.get), 'st_mean': C(amean(s0)),
    'rp_peak': C(max(LOG[pk].values())), 'rp_peak_piece': max(LOG[pk], key=LOG[pk].get), 'rp_peak_record': pk,
    'rp_peak_block': C(max(max(r) for r in J['temperature_k'])),
    'rp_mean': C(sum(amean(T) for T in LOG) / len(LOG)),
    'rp_mean_block': C(sum(sum(v * team_area[b] for v, b in zip(r, blocks)) / ta for r in J['temperature_k']) / len(LOG)),
    'power_w': sum(sum(r) for r in J['power_w']) / len(J['power_w']),
    'drowsy': 'drowsy_r' in J,
}
json.dump(summary, open(out / 'summary.json', 'w'), indent=1)
print(json.dumps(summary))
