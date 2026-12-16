| 기준 | n | D (team+D − team) | L2L_10 (− team) | L2L_10+D (− team) | 합 가정 (D + L2L_10) | 겹침 (결합 − 합) | D 상한 s=1 | L2L_10+D s=1 | S0 기준: L2L_10 − S0 | S0 기준: L2L_10+D − S0 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| stock r0.10 | 8 | -0.65 | -0.37 | -0.97 | -1.01 | +0.04 | -1.16 | -1.46 | -1.22 | -1.82 |
| stock r0.14 | 8 | -1.32 | -0.83 | -2.05 | -2.15 | +0.10 | -2.32 | -2.99 | -1.75 | -2.97 |
| stock r0.15 | 6 | -1.24 | -0.71 | -1.84 | -1.95 | +0.11 | -2.31 | -2.81 | -1.46 | -2.58 |
| corr r0.10 | 8 | -0.63 | +0.79 | +0.20 | +0.16 | +0.04 | -1.14 | -0.29 | -1.33 | -1.92 |
| corr r0.14 | 8 | -0.99 | +0.63 | -0.30 | -0.36 | +0.06 | -1.78 | -1.04 | -1.45 | -2.38 |
| corr r0.15 | 8 | -1.17 | +0.51 | -0.60 | -0.66 | +0.06 | -2.10 | -1.47 | -1.58 | -2.69 |


stock r0.14, 앱별 (K, team 대비; 괄호는 peak block)

| 앱 | s | team peak °C | D | L2L_10 | L2L_10+D | 겹침 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| blackscholes | 0.65 | 78.72 (core9_ren) | -1.51 (core9_ren) | -0.93 (core11_ren) | -2.26 (core11_ren) | +0.18 |
| bodytrack | 0.57 | 75.21 (core9_ren) | -1.10 (core9_ren) | -0.59 (core11_ren) | -1.60 (core11_ren) | +0.10 |
| canneal | 0.64 | 61.11 (router9) | -0.98 (router9) | +0.11 (core7_exu_s5) | -0.69 (core7_exu_s5) | +0.18 |
| dedup | 0.41 | 68.39 (core3_ren) | -0.53 (core3_ren) | +0.12 (core3_ren) | -0.41 (core3_ren) | -0.00 |
| fluidanimate | 0.65 | 72.30 (core15_ren) | -0.85 (core15_ren) | +0.14 (core15_ren) | -0.72 (core15_ren) | -0.01 |
| freqmine | 0.56 | 83.55 (core5_ren) | -2.33 (core5_ren) | -1.72 (core10_exu_s3) | -3.92 (core10_exu_s3) | +0.13 |
| streamcluster | 0.34 | 80.18 (core9_ren) | -1.02 (core9_ren) | -1.80 (core7_ren) | -2.72 (core7_ren) | +0.10 |
| swaptions | 0.57 | 84.14 (core9_ren) | -2.21 (core9_ren) | -2.00 (core9_exu_s3) | -4.09 (core9_exu_s3) | +0.12 |

stock r0.15, 앱별 (K, team 대비; 괄호는 peak block)

| 앱 | s | team peak °C | D | L2L_10 | L2L_10+D | 겹침 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| blackscholes | 0.65 | 80.62 (core9_ren) | -1.93 (core9_ren) | -1.28 (core7_ren) | -3.04 (core11_ren) | +0.18 |
| bodytrack | 0.57 | 76.71 (core9_ren) | -1.27 (core9_ren) | -0.69 (core11_ren) | -1.85 (core11_ren) | +0.11 |
| canneal | 0.64 | 61.73 (router9) | -1.03 (router9) | +0.09 (core7_exu_s5) | -0.76 (core7_exu_s5) | +0.18 |
| dedup | 0.41 | 69.25 (core3_ren) | -0.58 (core3_ren) | +0.11 (core3_ren) | -0.47 (core3_ren) | -0.00 |
| fluidanimate | 0.65 | 73.30 (core15_ren) | -0.95 (core15_ren) | +0.10 (core15_ren) | -0.86 (core15_ren) | -0.01 |
| streamcluster | 0.34 | 82.90 (core9_ren) | -1.65 (core9_ren) | -2.60 (core9_exu_s3) | -4.05 (core7_ren) | +0.20 |

corr r0.14, 앱별 (K, team 대비; 괄호는 peak block)

| 앱 | s | team peak °C | D | L2L_10 | L2L_10+D | 겹침 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| blackscholes | 0.65 | 71.86 (core10_exu) | -1.23 (core10_exu) | +0.47 (core9_exu_s3) | -0.71 (core9_exu_s3) | +0.04 |
| bodytrack | 0.57 | 69.26 (core9_exu) | -0.89 (core9_exu) | +1.06 (core9_exu_s3) | +0.18 (core9_exu_s3) | +0.02 |
| canneal | 0.64 | 60.55 (router9) | -0.97 (router9) | -0.30 (router9) | -1.15 (core7_exu_s5) | +0.12 |
| dedup | 0.41 | 64.99 (core6_mmu) | -0.57 (core6_mmu) | +1.18 (core6_exu_s3) | +0.63 (core6_exu_s3) | +0.02 |
| fluidanimate | 0.65 | 66.80 (core15_exu) | -0.82 (core15_exu) | +1.56 (core15_exu_s5) | +0.76 (core15_exu_s5) | +0.02 |
| freqmine | 0.56 | 76.71 (core10_lsu) | -1.30 (core10_lsu) | +0.30 (core5_exu_s3) | -0.95 (core5_exu_s3) | +0.05 |
| streamcluster | 0.34 | 74.86 (router9) | -0.89 (router9) | -0.30 (core9_exu_s4) | -1.02 (core9_exu_s4) | +0.17 |
| swaptions | 0.57 | 75.67 (core10_mmu) | -1.27 (core10_mmu) | +1.06 (core9_exu_s3) | -0.16 (core9_exu_s3) | +0.06 |
