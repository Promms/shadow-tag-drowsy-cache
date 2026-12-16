import json, glob, os
for f in sorted(glob.glob(os.path.expanduser('~/projects/swe3021-toolchain/p2check/combine_team/emu/*/emu.json'))):
    h = json.load(open(f)); x = h['history'][-1]
    print(f.split('/')[-2], len(h['history']), h['converged'], round(x['low_pct'], 1), round(x['stretch_mean_pct'], 2), round(x['stretch_max_pct'], 2), round(x['chip_w'], 1), round(x['mean_peak_c'], 2))
