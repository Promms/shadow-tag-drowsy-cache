import json, glob, os, sys
for pat in sys.argv[1:]:
    for f in sorted(glob.glob(os.path.expanduser(pat))):
        xs = [json.loads(l.split(' ', 2)[2]) for l in open(f) if l.startswith(tuple('abcdefghijklmnopqrstuvwxyz')) and '{' in l]
        print(f.split('/')[-1][:60], ' '.join(f"{x['low_pct']:.1f}" for x in xs))
