"""layout_bound step 3: bypass-safe area allocation on the exu sub-unit floorplan (screening, lin.py).

Sub-unit floorplan: exu split into McPAT sub-units (subblock.AREA). The single-cycle loop units (int ALU 'ialu', IQ
wakeup/select 'iq', complex ALU 'mul' result on the same bypass network) keep their area and stay contiguous; area is
added only to loop-external units: exu pieces 'rob', 'rf', 'fpu' and the blocks 'lsu', 'mmu', 'router'.

Structures (exu row and tile rows, bottom -> top; mmu and ren keep their place at the row ends):
  S0   [fpu, rf, rob, ialu, iq, mul]                    reference (loop cluster contiguous)
  CL   int ALU + IQ in two clusters with the RF/ROB between them:
       [fpu, ialu:0, iq:0, rf, rob, iq:1, ialu:1, mul]  (cluster-to-cluster bypass +1 cycle, 21264 style)
  SW   RF and ROB halves on both sides of the loop cluster:
       [fpu, rf:0, rob:0, ialu, iq, mul, rob:1, rf:1]
  L2S  half of the private L2 as a full-width row between the lsu row and the exu row (a real cool block between
       two hot rows): rows [llc,router], [l2:0, lsu], [l2:1], [mmu, exu..., ren], [ifu, rest]
Power of pieces: the baseline's per-core sub-unit power (unit_w_per_core), bus + leakage + rest spread by area
('area') or bus on ialu+mul ('fu'); split halves take half each.

  python3 safe.py search <out.json> --struct S0 [--kinds rob,rf,fpu,lsu,mmu,router] [--budget 1.0] [--step 0.05]
  python3 safe.py eval <out.jsonl> <designs.json>     every baseline (8 apps x pol x bl x r), both bus splits:
      peak of design, of S0 without added area, and the team block baseline
"""
import json, os, sys, itertools
from pathlib import Path
from multiprocessing import Pool
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lin, screen
from subblock import AREA
BLOCK_A = {'lsu': 2.12049, 'mmu': 0.10038, 'ren': 0.161322, 'router': 0.144, 'l2': 1.43069}
EXU = {
    'S0': ['fpu', 'rf', 'rob', 'ialu', 'iq', 'mul'],
    'CL': ['fpu', 'ialu:0', 'iq:0', 'rf', 'rob', 'iq:1', 'ialu:1', 'mul'],
    'SW': ['fpu', 'rf:0', 'rob:0', 'ialu', 'iq', 'mul', 'rob:1', 'rf:1'],
    'L2S': ['fpu', 'rf', 'rob', 'ialu', 'iq', 'mul'],
}


def piece_powers(b, bus):
    u = b.d['unit_w_per_core']
    exu = sum(b.P[f'core{i}_exu'] for i in range(16)) / 16; tot = sum(AREA.values()); rest = exu - sum(u.values())
    if bus == 'area':
        pw = {k: u[k] + (u['bus'] + rest) * AREA[k] / tot for k in AREA}
    else:
        fu = AREA['ialu'] + AREA['mul']
        pw = {k: u[k] + rest * AREA[k] / tot + (u['bus'] * AREA[k] / fu if k in ('ialu', 'mul') else 0) for k in AREA}
    return {k: max(v, 1e-6) for k, v in pw.items()}


def spec(struct, pw, add):
    """add: mm^2 per tile per unit (exu pieces or blocks)."""
    order = EXU[struct]
    area = {k: AREA[k] + add.get(k, 0.0) for k in AREA}
    pieces = []
    for p in order:
        k, h = (p.split(':') + [None])[:2]
        pieces.append((k, 0.5 if h is not None else 1.0))
    a = [area[k] * f for k, f in pieces]; w = [pw[k] * f for k, f in pieces]
    exu_rows = ['mmu'] + [f'exu:{j}' for j in range(len(pieces))] + ['ren']
    if struct == 'L2S':
        rows = [['llc', 'router'], ['l2:0', 'lsu'], ['l2:1'], exu_rows, ['ifu', 'rest']]
    else:
        rows = [['llc', 'router'], ['l2', 'lsu'], exu_rows, ['ifu', 'rest']]
    s = {'rows': rows, 'split': {'exu': a}, 'split_power': {'exu': w},
         'scale': {'exu': sum(a) / sum(AREA.values())}}
    if struct == 'L2S':
        s['split']['l2'] = [0.5, 0.5]
    for k in BLOCK_A:
        if add.get(k):
            s['scale'][k] = (BLOCK_A[k] + add[k]) / BLOCK_A[k]
    return s


def block_spec(add):
    """Team block model: exu grows by the added exu-piece area (uniformly), blocks as given."""
    ex = sum(v for k, v in add.items() if k in AREA)
    sc = {'exu': (sum(AREA.values()) + ex) / sum(AREA.values())} if ex else {}
    for k in BLOCK_A:
        if add.get(k):
            sc[k] = (BLOCK_A[k] + add[k]) / BLOCK_A[k]
    return {'scale': sc}


_c = {}
def peak(x):
    p, s = x
    if p not in _c: _c[p] = lin.Base(p)
    o = lin.steady(_c[p], s)
    return o['peak_k'], o['peak_block']


if __name__ == '__main__':
    mode, out = sys.argv[1], sys.argv[2]
    opt = {k[2:]: v for k, v in zip(sys.argv[3::2], sys.argv[4::2])}
    if mode == 'search':
        st = opt.get('struct', 'S0'); bus = opt.get('bus', 'area')
        kinds = opt.get('kinds', 'rob,rf,fpu,lsu,mmu,router').split(',')
        step, budget = float(opt.get('step', 0.05)), float(opt.get('budget', 1.0))
        bases = [p for k, p in screen.baselines({'pol': 'base', 'bl': opt.get('bl', 'corr'), 'r': opt.get('r', '0.14')})]
        pws = {p: piece_powers(lin.Base(p), bus) for p in bases}
        with Pool(int(os.environ.get('NJ', 14))) as pool:
            ref = [x[0] for x in pool.map(peak, [(p, spec('S0', pws[p], {})) for p in bases])]
            obj = lambda s_of: sum(x[0] - r for x, r in zip(pool.map(peak, [(p, s_of(p)) for p in bases]), ref)) / len(bases)
            add, path, spent = {}, [], 0.0
            path.append({'mm2': 0.0, 'obj': obj(lambda p: spec(st, pws[p], {})), 'add': {}})
            print(json.dumps(path[-1]), flush=True)
            while spent < budget - 1e-9:
                best = None
                for k in kinds:
                    a2 = dict(add); a2[k] = a2.get(k, 0.0) + step
                    m = obj(lambda p: spec(st, pws[p], a2))
                    if best is None or m < best[0]: best = (m, k, a2)
                add = best[2]; spent += step
                path.append({'mm2': round(spent, 3), 'kind': best[1], 'obj': best[0], 'add': dict(add)})
                print(json.dumps({'mm2': round(spent, 3), 'kind': best[1], 'obj': round(best[0], 3)}), flush=True)
                json.dump({'struct': st, 'bus': bus, 'kinds': kinds, 'path': path}, open(out, 'w'), indent=1)
    elif mode == 'eval':
        D = json.load(open(sys.argv[3]))       # {name: {"struct": .., "add": {..}}}
        J = []
        for key, p in screen.baselines():
            b = lin.Base(p)
            for bus in ('area', 'fu'):
                pw = piece_powers(b, bus)
                J.append((key, p, bus, 'S0ref', spec('S0', pw, {})))
                for n, d in D.items():
                    J.append((key, p, bus, n, spec(d['struct'], pw, d['add'])))
            for n, d in D.items():
                J.append((key, p, 'block', n, block_spec(d['add'])))
        with Pool(int(os.environ.get('NJ', 14))) as pool:
            R = pool.map(peak, [(p, s) for _, p, _, _, s in J])
        with open(out, 'w') as f:
            for (key, p, bus, n, _), (pk, blk) in zip(J, R):
                f.write(json.dumps(dict(key, bus=bus, design=n, peak=pk, block=blk, team=json.load(open(p))['steady_peak_k'])) + '\n')
