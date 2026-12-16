## 검증: team floorplan replay − 팀 표 (results/p2_cb_drowsy.csv)

| 앱 | 실행 | 평균 °C: replay / 팀 (차) | 최고 °C: replay / 팀 (차) | 칩 W: replay / 팀 (차) | passes | 열점 |
| --- | --- | --- | --- | --- | ---: | --- |
| blackscholes | base | 72.11 / 72.11 (+0.00) | 78.73 / 78.73 (+0.00) | 112.673 / 112.670 (+0.00) | 7 | core9_ren |
| bodytrack | base | 68.96 / 68.96 (-0.00) | 78.33 / 78.33 (+0.00) | 98.135 / 98.135 (-0.00) | 7 | core11_ren |
| canneal | base | 59.12 / 59.12 (+0.00) | 61.25 / 61.25 (+0.00) | 54.463 / 54.463 (-0.00) | 5 | router9 |
| dedup | base | 64.11 / 64.11 (+0.00) | 72.49 / 72.49 (+0.00) | 76.737 / 76.740 (-0.00) | 5 | core7_ren |
| fluidanimate | base | 65.75 / 65.75 (-0.00) | 73.28 / 73.28 (+0.00) | 84.375 / 84.380 (-0.00) | 6 | core9_ren |
| freqmine | base | 76.59 / 76.59 (+0.00) | 83.75 / 83.75 (+0.00) | 132.745 / 132.745 (+0.00) | 8 | core5_ren |
| streamcluster | base | 74.32 / 74.32 (+0.00) | 80.77 / 80.77 (+0.00) | 122.543 / 122.543 (-0.00) | 8 | core9_ren |
| swaptions | base | 76.32 / 76.32 (+0.00) | 84.15 / 84.15 (+0.00) | 131.602 / 131.600 (+0.00) | 7 | core9_ren |

## 검증: L2L_10 (base) 자기 정상 상태 peak Δ, replay 전체 loop vs layout_bound screening (stock r0.14), K

| 앱 | replay st: team / L2L_10 °C | replay Δ | screening Δ | 차 |
| --- | --- | ---: | ---: | ---: |
| blackscholes | 78.72 / 77.81 | -0.91 | -0.93 | +0.02 |
| bodytrack | 75.21 / 74.62 | -0.59 | -0.59 | -0.00 |
| canneal | 61.11 / 61.22 | +0.11 | +0.11 | +0.00 |
| dedup | 68.39 / 68.51 | +0.12 | +0.12 | +0.00 |
| fluidanimate | 72.30 / 72.44 | +0.14 | +0.14 | -0.00 |
| freqmine | 83.55 / 82.05 | -1.50 | -1.72 | +0.22 |
| streamcluster | 80.18 / 78.57 | -1.60 | -1.80 | +0.20 |
| swaptions | 84.14 / 82.38 | -1.76 | -2.00 | +0.24 |

## 최고 온도 (하위 유닛 조각 기준), °C. Δ는 K

| 앱 | base·team | base·L2L_10 | cb-drowsy·team | cb-drowsy·L2L_10 | L2L_10 (base 위) | cb-drowsy (team 위) | 결합 − base·team | L2L_10 몫 (cb-drowsy 위) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| blackscholes | 78.73 | 77.82 | – | – | | | | |
| bodytrack | 78.33 | 77.42 | – | – | | | | |
| canneal | 61.25 | 61.66 | – | – | | | | |
| dedup | 72.49 | 72.13 | – | – | | | | |
| fluidanimate | 73.28 | 73.45 | – | – | | | | |
| freqmine | 83.75 | 82.24 | – | – | | | | |
| streamcluster | 80.77 | 79.11 | – | – | | | | |
| swaptions | 84.15 | 82.39 | – | – | | | | |

## 평균 온도 (면적 평균), °C. Δ는 K

| 앱 | base·team | base·L2L_10 | cb-drowsy·team | cb-drowsy·L2L_10 | L2L_10 (base 위) | cb-drowsy (team 위) | 결합 − base·team | L2L_10 몫 (cb-drowsy 위) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| blackscholes | 72.11 | 71.09 | – | – | | | | |
| bodytrack | 68.96 | 68.10 | – | – | | | | |
| canneal | 59.12 | 58.74 | – | – | | | | |
| dedup | 64.11 | 63.57 | – | – | | | | |
| fluidanimate | 65.75 | 65.13 | – | – | | | | |
| freqmine | 76.59 | 75.08 | – | – | | | | |
| streamcluster | 74.32 | 73.14 | – | – | | | | |
| swaptions | 76.32 | 74.78 | – | – | | | | |

## 최고 온도 (팀 블록으로 읽음), °C. Δ는 K

| 앱 | base·team | base·L2L_10 | cb-drowsy·team | cb-drowsy·L2L_10 | L2L_10 (base 위) | cb-drowsy (team 위) | 결합 − base·team | L2L_10 몫 (cb-drowsy 위) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| blackscholes | 78.73 | 77.82 | – | – | | | | |
| bodytrack | 78.33 | 77.42 | – | – | | | | |
| canneal | 61.25 | 61.38 | – | – | | | | |
| dedup | 72.49 | 72.13 | – | – | | | | |
| fluidanimate | 73.28 | 73.45 | – | – | | | | |
| freqmine | 83.75 | 81.62 | – | – | | | | |
| streamcluster | 80.77 | 79.11 | – | – | | | | |
| swaptions | 84.15 | 82.14 | – | – | | | | |
