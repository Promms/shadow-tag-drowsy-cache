# gem5 GDVFS 쌍: team floorplan vs L2M_10

cycles = ROI ticks / 333 (same work). Low % = core x record share at the low point (gdvfs.json levels).
gain = 1 - L2S cycles / team cycles (GDVFS run faster on L2S_10). delay = the 'lrt' slowdown of the same app without
GDVFS (delay.json; window value where the run was stopped). net = gain - delay (first order: the design's extra
latencies applied to the L2S run). Prediction = emu_layout.py low % (last iteration).
Note: the online GDVFS reads each core's temperature as its hottest part, with a split part's temperature = the
power-share-weighted mean of its pieces (layout.install); the team floorplan reads block temperatures.

| 앱 | cycles vs HF base %: team / L2M_10 | 이득 % | 회수 % | 지연 비용 % (lr) | 순이득 % | 낮은 동작점 %: team / L2M_10 (예측) | peak 시간 평균 °C: team / L2M_10 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| swaptions | +7.29 / +5.52 | +1.65 | +24 | +0.52 | +1.13 | 62.8 / 48.3 (49.3 / 39.3) | 74.70 / 74.68 |
| blackscholes | +9.42 / +7.60 | +1.67 | +19 | – | – | 29.5 / 19.3 (29.5 / 19.3) | 74.58 / 74.60 |
| freqmine | +8.57 / +6.20 | +2.18 | +28 | +1.70 | +0.48 | 61.7 / 45.8 (48.8 / 38.1) | 74.68 / 74.66 |
| bodytrack | +4.86 / +2.51 | +2.24 | +48 | +2.64 | -0.40 | 19.6 / 10.0 (18.8 / 9.8) | 74.11 / 74.18 |
| streamcluster | +10.29 / +9.94 | +0.31 | +3 | – | – | 37.3 / 29.0 (42.8 / 32.2) | 74.59 / 74.56 |
| 평균 | | +1.61 (5앱) | | +1.62 (3앱) | +0.40 (3앱) | | |
