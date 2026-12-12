# gem5: GDVFS(74.5 °C)가 A10g floorplan에서 덜 걸리는가

cycles = ROI ticks / 333 (phases.json, warmup_end -> marker_end; same markers, same work). Low % = core x record share at
the low V/F point (gdvfs.json levels). Temperatures: online per-record core temperature (hottest part of each core,
gdvfs.json core_temp_c): time mean and max of the chip maximum. Recovery = (team cycles - A10g cycles) / (team cycles -
HF base cycles). Prediction = emu_layout.py (same start state as the run).

| 앱 | cycles vs HF base %: team / A10g | A10g vs team cycles % | 회수 % | 낮은 동작점 %: team / A10g (예측) | peak 시간 평균 °C: team / A10g | peak 최고 °C: team / A10g |
| --- | --- | --- | --- | --- | --- | --- |
| swaptions | +7.29 / +5.82 | -1.37 | +20 | 62.8 / 50.5 (49.3 / 40.1) | 74.70 / 74.69 | 74.92 / 74.92 |
| blackscholes | +9.42 / +7.75 | -1.53 | +18 | 29.5 / 20.2 (29.5 / 20.2) | 74.58 / 74.58 | 74.69 / 74.76 |
| freqmine | +8.57 / +6.71 | -1.71 | +22 | 61.7 / 49.1 (48.8 / 39.5) | 74.68 / 74.66 | 74.84 / 74.84 |
| bodytrack | +4.86 / +3.10 | -1.68 | +36 | 19.6 / 10.9 (18.8 / 10.7) | 74.11 / 74.02 | 74.71 / 74.76 |
