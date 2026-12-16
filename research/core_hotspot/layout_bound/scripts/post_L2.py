"""gem5 GDVFS pairs, team floorplan vs L2S_10 (sub-unit) -> table_gem5_safe.md, gem5_safe.json.
  python3 post_L2.py <PC1 layout_bound dir> <repo layout_bound dir> [design (L2S_10)] [delay tag (lrt)]
  (another design writes table_gem5_<design>.md, gem5_<design>.json)
cycles = ROI ticks / 333 (same work). Low % = core x record share at the low point (gdvfs.json levels).
gain = 1 - design cycles / team cycles (GDVFS run faster on the design). delay = the slowdown of the same app without
GDVFS under the design's delay tag (delay.json; tag l also from wire.json ld1; window value where the run was stopped).
net = gain - delay (first order: the design's extra latencies applied to the design run). Prediction = emu_layout.py low % (last iteration).
Note: the online GDVFS reads each core's temperature as its hottest part, with a split part's temperature = the
power-share-weighted mean of its pieces (layout.install); the team floorplan reads block temperatures.
"""
import json, sys
from pathlib import Path
P, O = Path(sys.argv[1]), Path(sys.argv[2])
DES = sys.argv[3] if len(sys.argv) > 3 else 'L2S_10'; DT = sys.argv[4] if len(sys.argv) > 4 else 'lrt'
SUF = 'safe' if DES == 'L2S_10' else DES
HF = P.parent / 'rconv_sweep/stage'
APPS = ['swaptions', 'blackscholes', 'freqmine', 'bodytrack', 'streamcluster']
delay = json.load(open(O / 'delay.json')) if (O / 'delay.json').exists() else {}
if DT == 'l' and (O / 'wire.json').exists():   # load +1 of the 4 apps measured in 5b (wire.json 'ld1', same knob)
    for a, w in json.load(open(O / 'wire.json')).items():
        if 'ld1' in w: delay.setdefault(f'{a}_l', {'d_pct': w['ld1']['d_pct'], 'kind': 'full'})


def cyc(f):
    e = {x['event']: x['sim_tick'] for x in json.load(open(f))}
    return (e['marker_end'] - e['warmup_end']) // 333


def run(a, l):
    log = P / f'runs_L/{a}_{l}.log'
    if not (log.exists() and 'rc=0' in log.read_text(errors='ignore')): return None
    g = json.load(open(P / f'runs_L/{a}_{l}/gdvfs.json')); n = len(g['levels']); pk = [max(r) for r in g['core_temp_c']]
    e = P / 'emu' / (f'{a}_gdvfs_team' if l == 'team' else f'{a}_gdvfs_gen_{l}_{a}_stock') / 'emu.json'
    return {'cycles': cyc(P / f'runs_L/{a}_{l}/phases.json'), 'low_pct': 100 * sum(map(sum, g['levels'])) / n / 16,
            'mean_peak_c': sum(pk) / n, 'max_peak_c': max(pk), 'emu_low_pct': json.load(open(e))['history'][-1]['low_pct']}


R = {}
for a in APPS:
    x = {'cycles_hf_base': cyc(HF / f'{a}_base/phases.json'), 'team': run(a, 'team'), DES: run(a, DES)}
    d = delay.get(f'{a}_{DT}'); x['delay_pct'] = d['d_pct'] if d else None; x['delay_kind'] = d['kind'] if d else None
    if x['team'] and x[DES]:
        t, v = x['team']['cycles'], x[DES]['cycles']
        x['gain_pct'] = 100 * (1 - v / t)
        loss = t - x['cycles_hf_base']
        x['recovery_pct'] = 100 * (t - v) / loss if loss > 0.005 * x['cycles_hf_base'] else None
        x['net_pct'] = x['gain_pct'] - x['delay_pct'] if x['delay_pct'] is not None else None
    R[a] = x
json.dump(R, open(O / f'gem5_{SUF}.json', 'w'), indent=1)
L = [f'# gem5 GDVFS 쌍: team floorplan vs {DES}', '', __doc__.split('\n', 3)[3].strip(), '',
     '| 앱 | cycles vs HF base %: team / ' + DES + ' | 이득 % | 회수 % | 지연 비용 % (' + DT + ') | 순이득 % | 낮은 동작점 %: team / ' + DES + ' (예측) | peak 시간 평균 °C: team / ' + DES + ' |',
     '| --- | --- | --- | --- | --- | --- | --- | --- |']
f = lambda v, s='+.2f': '–' if v is None else format(v, s)
ok = []
for a, x in R.items():
    t, v = x['team'], x[DES]
    if not (t and v):
        L.append(f'| {a} | 진행 중 | | | {f(x["delay_pct"])} | | | |'); continue
    ok.append(x)
    L.append(f"| {a} | {100 * (t['cycles'] / x['cycles_hf_base'] - 1):+.2f} / {100 * (v['cycles'] / x['cycles_hf_base'] - 1):+.2f} | {x['gain_pct']:+.2f} | "
             f"{f(x['recovery_pct'], '+.0f')} | {f(x['delay_pct'])}{'' if not x['delay_kind'] or x['delay_kind'] == 'full' else ' (창)'} | {f(x['net_pct'])} | "
             f"{t['low_pct']:.1f} / {v['low_pct']:.1f} ({t['emu_low_pct']:.1f} / {v['emu_low_pct']:.1f}) | {t['mean_peak_c']:.2f} / {v['mean_peak_c']:.2f} |")
if ok:
    def m(k):
        v = [x[k] for x in ok if x[k] is not None]
        return f'{sum(v) / len(v):+.2f} ({len(v)}앱)' if v else '–'
    L.append(f"| 평균 | | {m('gain_pct')} | | {m('delay_pct')} | {m('net_pct')} | | |")
(O / f'table_gem5_{SUF}.md').write_text('\n'.join(L) + '\n', encoding='utf8'); print('\n'.join(L))
