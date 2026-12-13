# L2S_10 전체 loop (sub-unit floorplan)

Peaks are taken over the split pieces (raw HotSpot files; bound json steady_piece_peak_k), not over the block means:
own = own steady state; win = time mean of the per-record piece peak over the first 1000 records (base policy: the run's
transient from its own steady state, intervals.ttrace; WaFFLe: window.ttrace, from the same layout's base-policy steady
state). Team baseline: c6_gating base runs (block floorplan).
dS = L2S_10 - S0_00 (both sub-unit floorplans), dT = L2S_10 - team block baseline.

| 정책 | 회계 | r | n | dS own | dS 창 | dT own | dT 창 | S0−team own | dS own 앱별 최소 / 최대 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | corr | 0.10 | 8 | -1.78 | -1.86 | +0.28 | +0.32 | +2.06 | -2.67 / -0.91 |
| base | corr | 0.14 | 8 | -1.94 | -2.02 | +0.14 | +0.18 | +2.08 | -2.94 / -0.94 |
| base | corr | 0.15 | 8 | -2.05 | -2.13 | +0.07 | +0.11 | +2.12 | -3.39 / -0.94 |
| base | stock | 0.10 | 8 | -1.71 | -1.76 | -0.95 | -0.98 | +0.76 | -3.06 / -0.97 |
| base | stock | 0.14 | 8 | -2.32 | -2.36 | -1.39 | -1.42 | +0.93 | -4.86 / -1.00 |
| base | stock | 0.15 | 6 | -1.85 | -1.90 | -1.07 | -1.12 | +0.78 | -3.65 / -1.01 |
| waffle | corr | 0.10 | 8 | -1.78 | -1.86 | +0.26 | +0.29 | +2.05 | -2.61 / -0.75 |
| waffle | corr | 0.14 | 8 | -1.92 | -2.02 | +0.15 | +0.13 | +2.07 | -2.88 / -0.76 |
| waffle | corr | 0.15 | 8 | -1.99 | -2.13 | +0.10 | +0.07 | +2.08 | -3.07 / -0.77 |
| waffle | stock | 0.10 | 8 | -1.79 | -1.80 | -1.01 | -0.99 | +0.78 | -2.96 / -0.81 |
| waffle | stock | 0.14 | 8 | -2.25 | -2.39 | -1.33 | -1.42 | +0.92 | -4.40 / -0.83 |
| waffle | stock | 0.15 | 6 | -1.72 | -1.95 | -0.95 | -1.13 | +0.76 | -2.28 / -0.84 |

## 앱별 (base 정책, corr r0.14 / stock r0.15): dS own, dT own, 열점 블록 (S0 → L2S_10)

| 앱 | corr r0.14 dS / dT | 열점 | stock r0.15 dS / dT | 열점 |
| --- | --- | --- | --- | --- |
| blackscholes | -1.90 / +0.06 | core9_exu_s4 → core9_exu_s4 | -2.07 / -1.70 | core9_exu_s5 → core7_ren |
| bodytrack | -1.97 / +0.43 | core9_exu_s3 → core9_exu_s3 | -1.67 / -1.20 | core9_exu_s3 → core11_ren |
| canneal | -0.94 / -0.36 | core5_exu_s5 → core5_exu_s5 | -1.01 / -0.06 | core5_exu_s5 → core7_exu_s5 |
| dedup | -1.56 / +0.75 | core6_exu_s3 → core6_exu_s3 | -1.49 / -0.21 | core6_exu_s3 → core3_ren |
| fluidanimate | -1.24 / +1.24 | core15_exu_s3 → core15_exu_s5 | -1.21 / -0.36 | core15_ren → core15_ren |
| freqmine | -2.94 / -0.52 | core5_exu_s3 → core5_exu_s3 | – | – |
| streamcluster | -2.11 / -0.67 | core9_exu_s4 → core9_exu_s4 | -3.65 / -2.92 | core9_exu_s5 → core7_ren |
| swaptions | -2.84 / +0.19 | core9_exu_s3 → core9_exu_s3 | – | – |
