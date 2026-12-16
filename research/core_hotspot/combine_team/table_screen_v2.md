46 combo_v2.jsonl
| 기준 | n | D (team+D − team) | L2L_10 (− team) | L2L_10+D (− team) | 합 가정 (D + L2L_10) | 겹침 (결합 − 합) | D 상한 s=1 | L2L_10+D s=1 | S0 기준: L2L_10 − S0 | S0 기준: L2L_10+D − S0 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| stock r0.10 | 8 | -0.65 | -0.37 | -0.96 | -1.01 | +0.05 | -0.78 | -1.09 | -1.22 | -1.82 |
| stock r0.14 | 8 | -1.31 | -0.83 | -2.04 | -2.15 | +0.11 | -1.58 | -2.29 | -1.75 | -2.96 |
| stock r0.15 | 6 | -1.24 | -0.71 | -1.83 | -1.95 | +0.12 | -1.57 | -2.13 | -1.46 | -2.57 |
| corr r0.10 | 8 | -0.62 | +0.79 | +0.20 | +0.16 | +0.04 | -0.76 | +0.08 | -1.33 | -1.91 |
| corr r0.14 | 8 | -0.99 | +0.63 | -0.29 | -0.36 | +0.07 | -1.21 | -0.48 | -1.45 | -2.37 |
| corr r0.15 | 8 | -1.17 | +0.51 | -0.59 | -0.66 | +0.07 | -1.42 | -0.82 | -1.58 | -2.68 |


stock r0.14, 앱별 (K, team 대비; 괄호는 peak block)

| 앱 | s | team peak °C | D | L2L_10 | L2L_10+D | 겹침 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| blackscholes | 0.99 | 78.72 (core9_ren) | -1.51 (core9_ren) | -0.93 (core11_ren) | -2.25 (core11_ren) | +0.19 |
| bodytrack | 0.86 | 75.21 (core9_ren) | -1.10 (core9_ren) | -0.59 (core11_ren) | -1.59 (core11_ren) | +0.10 |
| canneal | 0.97 | 61.11 (router9) | -1.00 (router9) | +0.11 (core7_exu_s5) | -0.69 (core7_exu_s5) | +0.20 |
| dedup | 0.61 | 68.39 (core3_ren) | -0.53 (core3_ren) | +0.12 (core3_ren) | -0.41 (core3_ren) | +0.00 |
| fluidanimate | 0.98 | 72.30 (core15_ren) | -0.84 (core15_ren) | +0.14 (core15_ren) | -0.71 (core15_ren) | -0.00 |
| freqmine | 0.85 | 83.55 (core5_ren) | -2.32 (core5_ren) | -1.72 (core10_exu_s3) | -3.90 (core10_exu_s3) | +0.14 |
| streamcluster | 0.51 | 80.18 (core9_ren) | -1.02 (core9_ren) | -1.80 (core7_ren) | -2.71 (core7_ren) | +0.10 |
| swaptions | 0.87 | 84.14 (core9_ren) | -2.20 (core9_ren) | -2.00 (core9_exu_s3) | -4.07 (core9_exu_s3) | +0.13 |

stock r0.15, 앱별 (K, team 대비; 괄호는 peak block)

| 앱 | s | team peak °C | D | L2L_10 | L2L_10+D | 겹침 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| blackscholes | 0.99 | 80.62 (core9_ren) | -1.92 (core9_ren) | -1.28 (core7_ren) | -3.02 (core11_ren) | +0.19 |
| bodytrack | 0.86 | 76.71 (core9_ren) | -1.26 (core9_ren) | -0.69 (core11_ren) | -1.84 (core11_ren) | +0.12 |
| canneal | 0.97 | 61.73 (router9) | -1.05 (router9) | +0.09 (core7_exu_s5) | -0.75 (core7_exu_s5) | +0.21 |
| dedup | 0.61 | 69.25 (core3_ren) | -0.58 (core3_ren) | +0.11 (core3_ren) | -0.46 (core3_ren) | +0.01 |
| fluidanimate | 0.98 | 73.30 (core15_ren) | -0.95 (core15_ren) | +0.10 (core15_ren) | -0.84 (core15_ren) | -0.00 |
| streamcluster | 0.51 | 82.90 (core9_ren) | -1.65 (core9_ren) | -2.60 (core9_exu_s3) | -4.04 (core7_ren) | +0.21 |

corr r0.14, 앱별 (K, team 대비; 괄호는 peak block)

| 앱 | s | team peak °C | D | L2L_10 | L2L_10+D | 겹침 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| blackscholes | 0.99 | 71.86 (core10_exu) | -1.22 (core10_exu) | +0.47 (core9_exu_s3) | -0.70 (core9_exu_s3) | +0.05 |
| bodytrack | 0.86 | 69.26 (core9_exu) | -0.89 (core9_exu) | +1.06 (core9_exu_s3) | +0.19 (core9_exu_s3) | +0.02 |
| canneal | 0.97 | 60.55 (router9) | -0.99 (router9) | -0.30 (router9) | -1.14 (core7_exu_s5) | +0.15 |
| dedup | 0.61 | 64.99 (core6_mmu) | -0.57 (core6_mmu) | +1.18 (core6_exu_s3) | +0.63 (core6_exu_s3) | +0.02 |
| fluidanimate | 0.98 | 66.80 (core15_exu) | -0.81 (core15_exu) | +1.56 (core15_exu_s5) | +0.78 (core15_exu_s5) | +0.02 |
| freqmine | 0.85 | 76.71 (core10_lsu) | -1.30 (core10_lsu) | +0.30 (core5_exu_s3) | -0.94 (core5_exu_s3) | +0.07 |
| streamcluster | 0.51 | 74.86 (router9) | -0.90 (router9) | -0.30 (core9_exu_s4) | -1.02 (core9_exu_s4) | +0.19 |
| swaptions | 0.87 | 75.67 (core10_mmu) | -1.26 (core10_mmu) | +1.06 (core9_exu_s3) | -0.14 (core9_exu_s3) | +0.06 |
