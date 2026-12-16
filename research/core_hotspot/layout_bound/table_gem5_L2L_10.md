# gem5 GDVFS 쌍: team floorplan vs L2L_10

cycles = ROI ticks / 333 (same work). Low % = core x record share at the low point (gdvfs.json levels).
gain = 1 - design cycles / team cycles (GDVFS run faster on the design). delay = the slowdown of the same app without
GDVFS under the design's delay tag (delay.json; tag l also from wire.json ld1; window value where the run was stopped).
net = gain - delay (first order: the design's extra latencies applied to the design run). Prediction = emu_layout.py low % (last iteration).
Note: the online GDVFS reads each core's temperature as its hottest part, with a split part's temperature = the
power-share-weighted mean of its pieces (layout.install); the team floorplan reads block temperatures.

| 앱 | cycles vs HF base %: team / L2L_10 | 이득 % | 회수 % | 지연 비용 % (l) | 순이득 % | 낮은 동작점 %: team / L2L_10 (예측) | peak 시간 평균 °C: team / L2L_10 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| swaptions | 진행 중 | | | +0.33 | | | |
| blackscholes | 진행 중 | | | +1.30 | | | |
| freqmine | +8.57 / +6.24 | +2.15 | +27 | +1.35 | +0.80 | 61.7 / 46.1 (48.8 / 38.3) | 74.68 / 74.66 |
| bodytrack | +4.86 / +2.41 | +2.34 | +50 | +1.15 | +1.19 | 19.6 / 10.1 (18.8 / 9.9) | 74.11 / 74.18 |
| streamcluster | 진행 중 | | | +0.91 | | | |
| 평균 | | +2.24 (2앱) | | +1.25 (2앱) | +1.00 (2앱) | | |
