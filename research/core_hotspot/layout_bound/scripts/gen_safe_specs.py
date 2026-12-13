"""Per-app layout spec files for the sub-unit designs (split_power from that app's base-policy r0.14 baseline of the
accounting): layouts/gen/<design>_<app>_<bl>.json.  python3 gen_safe_specs.py <designs.json> <names,...>"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lin, screen, safe
D = json.load(open(sys.argv[1])); out = Path(__file__).resolve().parent.parent / 'layouts/gen'; out.mkdir(exist_ok=True)
for name in sys.argv[2].split(','):
    for key, p in screen.baselines({'pol': 'base', 'r': '0.14'}):
        pw = safe.piece_powers(lin.Base(p), 'area')
        s = safe.spec(D[name]['struct'], pw, D[name]['add'])
        json.dump(s, open(out / f"{name}_{key['app']}_{key['bl']}.json", 'w'))
print(sorted(x.name for x in out.iterdir())[:3], len(list(out.iterdir())))
