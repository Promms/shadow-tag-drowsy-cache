# gem5 GDVFS 쌍: team floorplan vs L2S_10

cycles = ROI ticks / 333 (same work). Low % = core x record share at the low point (gdvfs.json levels).
gain = 1 - L2S cycles / team cycles (GDVFS run faster on L2S_10). delay = the 'lrt' slowdown of the same app without
GDVFS (delay.json; window value where the run was stopped). net = gain - delay (first order: the design's extra
latencies applied to the L2S run). Prediction = emu_layout.py low % (last iteration).
Note: the online GDVFS reads each core's temperature as its hottest part, with a split part's temperature = the
power-share-weighted mean of its pieces (layout.install); the team floorplan reads block temperatures.

| 앱 | cycles vs HF base %: team / L2S_10 | 이득 % | 회수 % | 지연 비용 % (lrt) | 순이득 % | 낮은 동작점 %: team / L2S_10 (예측) | peak 시간 평균 °C: team / L2S_10 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| swaptions | +7.29 / +5.30 | +1.85 | +27 | +0.82 (창) | +1.03 | 62.8 / 46.3 (49.3 / 37.8) | 74.70 / 74.68 |
| blackscholes | +9.42 / +7.17 | +2.06 | +24 | +3.34 (창) | -1.28 | 29.5 / 18.0 (29.5 / 17.9) | 74.58 / 74.57 |
| freqmine | +8.57 / +5.91 | +2.45 | +31 | – | – | 61.7 / 43.7 (48.8 / 36.4) | 74.68 / 74.65 |
| bodytrack | +4.86 / +2.12 | +2.61 | +56 | +2.99 (창) | -0.38 | 19.6 / 8.7 (18.8 / 8.6) | 74.11 / 74.12 |
| streamcluster | +10.29 / +9.32 | +0.88 | +9 | +5.45 (창) | -4.57 | 37.3 / 27.8 (42.8 / 30.7) | 74.59 / 74.55 |
| 평균 | | +1.97 (5앱) | | +3.15 (4앱) | -1.30 (4앱) | | |
