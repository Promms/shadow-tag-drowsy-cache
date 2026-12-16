# layout_bound: 전력은 그대로, 열이 빠지는 길을 바꾸는 후보 (floorplan, 배치)

owner 연구 노트(팀 보고서 문장 아님). HF 팀 run(8앱, 22 nm, base/WaFFLe, revision 49df514)의 기록별 전력, HotSpot 재실행, 그리고 gem5 16 run(5절 GDVFS 쌍 8, 5b절 배선 지연 8)을 썼다. 기준선은 `c6_gating/work`의 base run(팀 floorplan, stock/corr, r_convec 0.10/0.14/0.15)이고, 그 가운데 수렴한 92개(r 0.15 stock freqmine·swaptions 4개 제외)를 썼다.

## 결론 표

8앱 평균 Δ 자기 정상 상태 peak(K), 팀 floorplan 대비. 판정 기준: corr r0.14 ≤ −1.0 K, 추정 성능 비용 ≤ 2%, r0.10에서도 절반 이상 남을 것.

| 후보 | 대표 변형 | corr r0.14 | corr r0.10 | stock r0.14 | WaFFLe 위 corr r0.14 | 비용 | 팀과 겹침 | 판정 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1a 열점 블록 면적 확대, tile이 커짐 | A10g: exu +0.5, lsu +0.3, mmu +0.1, router +0.1 mm²/tile (tile +7.3%) | **−1.15** (−0.75 ~ −1.64) | −1.00 | −1.35 | −1.10 | 다이 +7.3%. 블록 안 배선 exu ×1.10, lsu ×1.07. gem5 상한: int ALU bypass가 1 cycle 늘면 +3.0 ~ +7.9% cycles, load가 1 cycle 늘면 +0.3 ~ +1.4% (5b절) | 없음 | **보류**: 열은 기준을 넘는다. 그러나 이득의 큰 몫이 exu에서 오고, exu 배선이 bypass cycle을 하나 늘리면 비용이 2%를 넘는다. 늘리지 않는다는 근거(회로 수준)가 있어야 유지 |
| 1a′ exu를 빼고 lsu·mmu·router만 | A12n: lsu +0.9, mmu +0.2, router +0.1 mm²/tile (tile +8.7%) | −1.01 (−0.40 ~ −2.36) | −0.84 | −1.38 | −0.88 | 다이 +8.7%. load 경로 상한 +0.3 ~ +1.4%. mmu ×3, router ×1.7의 지연은 재지 않았다 | 없음 | **경계 유지**: base 평균은 기준을 겨우 넘고 r0.10에서 83%가 남는다. WaFFLe 위에서는 −0.88이다. exu 열점 앱 4개(blackscholes, bodytrack, dedup, fluidanimate)는 −0.4 ~ −0.7 K뿐이다(열점이 exu로 옮겨 감) |
| 1a 같은 방식, 두 배 | A20g: +2.0 mm²/tile (tile +14.5%) | −1.90 | −1.66 | −4.03 | −1.80 | 다이 +14.5% | 없음 | 1a와 같은 판정, 면적 비용 두 배 |
| 1c 같은 방식, exu 하위 유닛 해상도 (screening만) | +0.2 mm²/tile을 int ALU 0.10, complex ALU 0.05, IQ 0.05에 (tile +1.5%) | −1.06 (S 대비; 순서·bus 배분에 따라 −1.03 ~ −1.54) | −1.03 ~ −1.49 | −1.04 ~ −1.92 | – | 다이 +1.5%. int ALU 묶음 면적 ×1.65(bypass 배선 ×1.28): bypass +1 cycle이면 +3.0 ~ +7.9% | 없음 | **접기**: 키우는 곳이 바로 bypass loop다. 그리고 기준(S)이 팀 block 모델보다 +1.7 ~ +3.0 K 뜨겁다. bypass를 건드리지 않는 조각(FPU, RF, ROB)과 블록에만 주면 +0.5 mm²에서 S 대비 −1.05 K다(대부분 ROB와 mmu, `sub_grow_noalu_corr.json`) |
| 1b 면적을 L2·LLC에서 가져옴 (다이 고정) | A10d / A20d | −0.87 / −1.33 | −0.79 / −1.25 | −1.11 / −3.40 | −0.84 / −1.30 | L2·LLC 용량 −22% / −45% | 없음 | 접기 (A10d는 1 K 미달, A20d는 용량 절반이라 성능 비용 2% 이하로 보기 어렵다) |
| 1 대조: 같은 면적을 모든 블록에 고르게 | uniform_eq (+7.3 / +14.6%) | −0.56 / −1.06 | −0.48 / −0.91 | −0.90 / −1.69 | – | 다이 면적 | – | 1a의 "겨냥" 몫은 −0.59 / −0.85 K |
| 1 대조: 늘린 면적을 블록 옆 빈 공간(0 W)으로 | A10w / A20w | −0.53 / −0.73 | −0.41 / −0.56 | −2.92 / −3.21 | – | 다이 면적 | – | 블록 자체 밀도를 낮춰야 한다(빈 공간만 붙이면 고른 확대와 같다) |
| 2 tile 안 재배치 (블록 순서·행) | R1 (탐색, 블록 쪼개지 않음) | −0.68 (−0.45 ~ −1.06) | −0.64 | −1.79 | −0.66 | lsu와 exu 사이에 LLC 띠(0.8 mm)가 들어간다: load-use 경로가 길어진다 | 없음 (팀 floorplan은 팀의 가정, EXPERIMENTS 3.2) | 접기 |
| 2 exu·lsu를 반씩 쪼개 떼어 놓음 | R2 (탐색) | −0.83 | −0.76 | −1.72 | – | 실행 유닛을 두 cluster로 나누는 것과 같다 | 없음 | 접기 |
| 3 tile 뒤집기 | checker_xy (가장 나은 패턴) | −0.13 | −0.09 | +0.06 | – | 0 | 없음 | 접기 |
| 4 thread 배치 | 앱별 oracle 탐색 / 고정 규칙(loo) | −0.21 / +0.14 | −0.21 / +0.13 | −0.64 / −0.01 | −0.35 / −0.14 | 이동 비용 0 가정 | owner bound_hotspot(stock)과 같은 결과 | 접기 |
| 5 core를 보는 WaFFLe bank 선택 | 꺼진 way를 열점 가까운 bank로 | ≥ −0.07 (앱별) | ≥ −0.09 | ≥ −0.09 | (WaFFLe만) | miss 영향 평가 안 함 | 팀 EXPERIMENTS 6.1(bank 안 way 위치 0.017 K)과 같은 원인 | 접기 |

- 후보 1·2·3은 screening(`table_screen_*.md`)과 전체 loop(`table_full.md`)가 corr에서 0.01 K 안, stock에서 0.2 K 안으로 맞는다.
- 33 ms 창 지표도 정상 상태 값과 거의 같다(A10g corr r0.14: own −1.15, 창 −1.16 K). 블록 밀도를 바꾸는 효과는 방열판(약 14 s)을 거치지 않고 die·spreader(ms 단위)에서 나기 때문이다. C6(창 −0.03 K)과 다른 점이다.

### 후보 1a의 근거와 한계
- **열점 이동이 없다.** 8앱 모두 줄고, 가장 작은 앱은 dedup −0.75 K다(corr r0.14). 열점은 같은 블록에 남거나(5앱) 다음 블록(exu, lsu)으로 옮겨 간다(dedup mmu→exu, streamcluster router→lsu, swaptions mmu→lsu). 탐색이 면적을 exu와 lsu에 많이 준 이유다(`table_full_apps.md`, `table_search.md`).
- **r_convec 의존이 작다.** r0.10에서 −1.00 K로 87%가 남는다. 블록 위쪽 수직 저항을 줄이는 효과라 heatsink 저항에 덜 민감하다. vf90(r0.10에서 73%)이나 C6 T_th 100(74%)보다 덜 줄어든다.
- **WaFFLe와 더해진다.** WaFFLe 위에서 −1.10 K로, base 위(−1.15)와 거의 같다. WaFFLe는 LLC 누설, 1a는 core 블록 밀도를 다루므로 겹치지 않는다.
- **비용: 면적, 그리고 exu 배선(5b절에서 gem5로 상한을 쟀다).** +7.3% 면적의 절반 남짓(−0.56 K)은 다이가 커져서 생기는 몫이다. 겨냥해서 생기는 몫은 −0.59 K다. 빈 공간을 블록 옆에 붙이기만 하면 −0.53 K로 고른 확대와 같다. 그래서 이득을 얻으려면 블록 자체의 밀도를 낮춰야 한다(셀 사용률을 낮추거나 블록을 늘려 놓기). 그러면 블록 안 배선이 exu ×1.10, lsu ×1.07 길어진다. 이 배선이 bypass·LSQ 검색 같은 임계 loop에 있으면 주파수나 cycle 비용이 생긴다. 배선이 cycle을 하나 늘리는 경우를 gem5로 쟀다(5b절). int ALU +1 cycle은 +3.0 ~ +7.9%, load +1 cycle은 +0.3 ~ +1.4%다. 그래서 exu를 늘리는 변형(A10g, 1c)은 bypass가 cycle 안에 남는다는 회로 근거가 있어야 하고, lsu 쪽만 늘리는 변형(A12n)은 최악에도 1.4% 안이다. 문헌은 방향만 확인했다. thermal-aware floorplanning이 임계 단계 사이 배선을 늘려 성능을 깎을 수 있다는 것이다(Sankaranarayanan et al., JILP 2005; Chakravorty, Ranjan, Balasubramonian, Utah TR). 숫자는 확인하지 못했다.
- **McPAT 면적 타당성:** 1a는 McPAT 면적을 그대로 두고 블록만 늘린다(같은 회로, 같은 누설). 1b가 쓰는 L2·LLC 축소는 SRAM 면적 ∝ 용량 가정에서 용량을 직접 줄인다. A10d는 L2 1.43 → 1.11 mm², LLC bank 3.06 → 2.38 mm²(약 16 way 중 3.6 way)다. 팀 WaFFLe run의 평균 꺼진 way는 bodytrack·streamcluster 6–7, blackscholes 5.3, swaptions 3.2, canneal·dedup·fluidanimate·freqmine 0이다(`table_perm_ways.md`, `ways_now`). 용량이 필요한 앱이 있으므로 1b는 접었다.
- **block 모델 한계 → 하위 블록으로 확인 (`table_subblock.md`, `scripts/subblock.py`):** HotSpot block 모델은 블록 안 전력을 고르게 둔다. 그래서 exu를 McPAT 하위 유닛 6조각으로 나눠 다시 쟀다. 면적은 McPAT 값이고, 전력은 그 회계의 하위 유닛 전력이다. 조각 순서는 모르므로 두 가지로 했다.
  - 나누기만 해도 corr peak이 평균 +1.68 ~ +1.82 K 오른다. int ALU, IQ, complex ALU 조각이 1.2–1.8 W/mm²로 열점이 된다(exu 평균 0.77, FPU 0.4–0.8, RF 0.2–0.8). block 모델이 exu 열점을 낮게 보는 것이다.
  - 그 위에서 A10g(exu 조각을 모두 같은 비율로 키움)는 −1.34 / −1.46 K다. block 모델 값 −1.15 K보다 크다. 하위 블록 해상도에서도 1a는 남는다.
  - 예외는 canneal이다. 나누면 열점이 router에서 exu 조각으로 옮겨 가고, A10g 효과가 −1.01에서 −0.68 K로 준다.
  - 이 확인도 r0.14 base screening이다. 전체 loop와 다른 r은 하지 않았다.
- 팀 floorplan(tile 안 행 배치)도 팀이 정한 가정이다(`p2_thermal.ROWS`, EXPERIMENTS 3.2).
- **GDVFS와 함께 쓰면(5절):** 온도 대신 성능으로 돌려받는다. 에뮬레이션에서 A10g는 GDVFS 낮은 동작점 시간을 19–43% 줄인다(core 평균 늘어남: blackscholes 10.4 → 7.1%, bodytrack 5.8 → 3.3%, freqmine 16.1 → 13.0%, streamcluster 3.9 → 2.9%, swaptions 17.0 → 13.8%). 단, 가장 느린 core 기준(barrier)으로는 거의 그대로다(32.7 → 32.2%). gem5에서 GDVFS run이 1.37–1.71% 빨라졌다(4앱, 5절).

## 1. 방법

### screening (`scripts/lin.py`, `screen.py`)
- 기준선 run의 블록 평균 전력 P̄과 정상 상태 T0를 쓴다. 블록 b의 전력은 P_b(T) = P̄_b + f_b·dLeak_b/dT(T0_b)·(T_b − T0_b)로 선형화했다. f_b = 그 run의 평균 누설 / 누설 표 값(core 블록), P̄/누설 표(LLC), 1(router, mc)이다.
- 정상 상태는 새 floorplan으로 HotSpot block 모델 steady를 반복해서 푼다(고정점, 0.005 K). HotSpot 한 번이 27 ms다.
- 팀 floorplan에서는 92개 기준선 전부를 정확히 재현한다(차 0).
- 기준선 92개 × 변형 약 140개를 이렇게 풀었다(`table_screen_area.md`, `table_screen_layout.md`).

### layout 생성기 (`scripts/layout.py`)
- 팀 `p2_thermal.floorplan`을 일반화했다. tile 행(아래→위), 블록 면적 배율, 면적 가져올 블록(donor), 블록 쪼개기(split, 전력 몫 지정 가능), tile별 뒤집기, tile 순서를 정할 수 있다.
- 기본값은 팀 floorplan과 같다(LLC+router 띠가 맨 아래 행).
- 바꾼 .flp는 `flp/`(team, A10g, A20g, R1, R2, mirror_checker_xy), spec은 `layouts/*.json`이다.

### 전체 loop (`scripts/bound_layout.py`, `runs.sh`)
- c6_gating `bound_c6.py`에 `--layout`을 더했다. 쪼갠 블록은 전력을 조각으로 나누고, 누설용 온도는 조각 평균이다. `--ways-map`(후보 5용)도 있지만 쓰지 않았다.
- `--layout team`은 기준선과 0.000 K 같다.
- 5 layout × 92 기준선(+r0.15 stock freqmine·swaptions는 기준선이 수렴하지 않아 뺐다)이다. 기록 loop, 누설 되먹임, 0.02 K 규칙은 기준선과 같다.
- 창 지표: base 정책은 자기 정상 상태에서 시작한 앞 1000 기록이다. WaFFLe는 같은 layout의 base 정책 정상 상태에서 시작한다(팀 기준선은 c6_gating과 같다).

### 탐색 (`scripts/search_layout.py`)
- **면적 greedy:** 한 단계마다 0.1 mm²/tile을 목적함수(corr r0.14 base 8앱 평균)를 가장 많이 낮추는 블록 종류에 준다.
  - corr grow: +1.0 → −1.15 K, +2.0 → −1.91 K.
  - r0.10: −1.00 / −1.68 K.
  - l2+llc donor: −0.87 / −1.32 K.
  - llc donor: −0.86 / −1.25 K.
  - stock grow: −3.81 / −4.85 K. stock은 ren 밀도가 큰 회계라 크다.
- **행 배치 국소 탐색:** 교환, 이동, 새 행 만들기, 행 교환을 썼다. 시작은 팀 배치와 손 배치 H2이고 2000회까지 돌렸다. 블록 가로세로비는 ≤ 6이다(팀 floorplan 최대 5.6).
  - 쪼개지 않으면 최선 −0.68 K(R1)다.
  - exu·lsu를 쪼개면 −0.83 K(R2)다.
  - exu·lsu·ifu를 쪼개면 −0.83 K다.
  - stock 목적함수로는 −2.42 K(ren을 떼어 놓음)다.

### thread 배치, bank 선택 (`scripts/perm_bound.py`)
- R 행렬(145×145, r별 HotSpot steady 145번)에 선형 누설을 넣어 ΔT = (I − R S)⁻¹ R ΔP로 계산했다. R P̄ + T_amb는 기준선을 1e-8 K로 재현한다.
- **tile 위치:** 모든 tile이 같은 평균 thread를 돌리면 가운데 4 tile이 모서리 4 tile보다 0.7–1.6 K 뜨겁다(corr r0.14, 앱별). thread 16개가 tile 16개를 다 채우므로 이 차이를 피할 곳이 없다. 그래서 배치 이득은 thread 사이 전력 차이(core W 최대−최소 0.1–3.7 W)에서만 나온다.
- **후보 5:** WaFFLe의 꺼진 way는 bodytrack·streamcluster에서 이미 bank마다 6–7개(최대 8)다. 나머지 앱은 0–5개다. way 하나는 bank 누설의 4.8%(약 0.03 W)이고 bank와 옆 core 사이 옆 방향 저항이 크다(lateral/vertical ≈ 47). 그래서 bank를 골라도 ≤ 0.09 K다.

## 2. 현재 floorplan의 이웃 (`table_neigh_team.md`, `table_neigh_R1.md`, `table_neigh_R2.md`)
- 팀 tile 9 기준이다. exu(0.77 W/mm²)는 lsu(0.69)와 2.0 mm를 맞대고, 작은 mmu(0.95)와 ren(0.62)이 exu 양 끝에 붙어 있다.
- tile 경계에서는 tile i의 ren과 tile i+1의 mmu가 0.75 mm를 맞댄다.
- 차가운 L2(0.18)와 LLC(0.19)는 exu와 1.4 mm, lsu와 2.0 mm만 닿는다.
- corr 회계에서 tile 안 core 블록 온도 차는 1–2 K뿐이다(예: blackscholes exu 71.9, mmu 71.8, ren 71.6, lsu 70.9, ifu 70.0 °C). 그래서 배치만 바꾸는 후보(2·3·4)의 여유는 이 1–2 K 안이다. 블록 밀도를 낮추면(1) 이 상한을 넘을 수 있다.

## 3. 잡음과 신뢰 범위
- 모두 같은 기록 전력에 후처리로 얹은 비교라 gem5 run 사이 잡음(8앱 평균 약 0.7 K)이 없다.
- screening과 전체 loop 차: corr 0.000–0.03 K, stock 0.004–0.21 K(A20g stock r0.14, 열점 이동이 큰 경우).

## 4. 버린 것과 이유
- mirror 패턴: checker_x·cols_x·rows_y는 오히려 +0.1 ~ +0.6 K다. 이웃 tile의 ren·mmu나 router끼리 맞닿게 된다.
- 손 배치 H1–H5: −0.18 ~ +0.12 K(corr)다. H5(ren을 가운데로)는 stock에서 −1.20 K로, stock의 ren 열점에만 맞는 배치다.
- thread 고정 규칙(loo): 앱마다 뜨거운 thread가 달라 오히려 +0.14 K다.

## 5. gem5 확인: A10g floorplan에서 GDVFS가 덜 걸리는가 (`table_gem5.md`, `gem5.json`)

조건:
- 앱 4개(swaptions, blackscholes, freqmine, bodytrack) × {team, A10g}, 8 run(동시 4)이다.
- 같은 gem5-c6 바이너리를 쓴다(`--c6` 없이는 팀 바이너리와 같다, c6_gating). checkpoint·마커, LRU, r_convec 0.15, stock 회계도 같다.
- 차이는 `--layout`(p2_fs.py, 옵션을 안 주면 동작 같음)과 시작 상태다. 시작 상태는 각 floorplan의 자기 일관 GDVFS 상태다(emu `start.steady`). c6_gating 설계 B에서 같은 시작 상태가 이득을 가린 문제를 피하려고 이렇게 했다.
- 스크립트는 `scripts/run_L.sh`, `queue_L.sh`이고, 에뮬레이션 예측은 `table_emu_gdvfs.md`에 있다.
- 확인: A10g run의 `thermal/chip.flp`는 A10g 형상이다(tile 폭 3.84 mm, lsu 2.42 mm).

| 앱 | cycles vs HF base %: team / A10g | A10g vs team cycles % | 회수 % | 낮은 동작점 %: team / A10g (예측) | peak 시간 평균 °C: team / A10g | peak 최고 °C: team / A10g |
| --- | --- | --- | --- | --- | --- | --- |
| swaptions | +7.29 / +5.82 | -1.37 | +20 | 62.8 / 50.5 (49.3 / 40.1) | 74.70 / 74.69 | 74.92 / 74.92 |
| blackscholes | +9.42 / +7.75 | -1.53 | +18 | 29.5 / 20.2 (29.5 / 20.2) | 74.58 / 74.58 | 74.69 / 74.76 |
| freqmine | +8.57 / +6.71 | -1.71 | +22 | 61.7 / 49.1 (48.8 / 39.5) | 74.68 / 74.66 | 74.84 / 74.84 |
| bodytrack | +4.86 / +3.10 | -1.68 | +36 | 19.6 / 10.9 (18.8 / 10.7) | 74.11 / 74.02 | 74.71 / 74.76 |

- **A10g floorplan에서 GDVFS run이 1.37–1.71% 빠르다(4앱 평균 −1.57%).** GDVFS가 잃은 cycle의 18–36%를 되찾는다. 8 run 모두 rc=0이다.
- 낮은 동작점 시간은 상대적으로 19–44% 준다(team → A10g). 에뮬레이션이 예측한 상대 감소(19–43%)와 맞는다. blackscholes와 bodytrack은 절대값도 0.8 %p 안에서 맞는다. swaptions와 freqmine은 gem5 쪽 절대값이 13 %p 크다. c6_gating 설계 B에서 같은 두 앱에서 본 차이와 같다.
- 온도는 두 floorplan이 같다(peak 시간 평균 차 ≤ 0.09 K). GDVFS가 74.5 °C에 붙잡고 있으므로, floorplan 이득이 온도가 아니라 시간으로 나온 것이다.
- **잡음:** 같은 앱의 run 두 개 사이 cycle 차이는 c6_gating 4절에서 swaptions 0.00%, blackscholes −0.01%, bodytrack +0.08%, freqmine +0.05%였다(base vs WaFFLe). 이 측정은 그 바닥보다 17배 이상 크다.
- 범위: GDVFS가 걸리는 4앱만 했다. streamcluster(에뮬레이션 −1.0 %p)는 돌리지 않았다. canneal, dedup, fluidanimate는 GDVFS가 걸리지 않는다.

## 5b. 배선 지연 민감도 (gem5, `table_wire.md`, `wire.json`)

조건:
- GDVFS 없이 HF base run과 같은 바이너리·checkpoint·마커·옵션으로 돌렸다. `--op-lat-add`(p2_fs.py, 옵션을 안 주면 동작 같음)만 다르다.
- IntAlu +1은 int ALU 묶음을 늘려 bypass가 한 cycle 길어지는 경우다. load +1은 lsu를 늘려 load-to-use가 한 cycle 길어지는 경우다. 둘 다 상한 쪽이다. 배선이 1.07–1.10배 길어진다고 반드시 cycle이 느는 것은 아니다.
- 기준은 HF base cycles다.

| 앱 | IntAlu +1: cycles % | load +1: cycles % |
| --- | --- | --- |
| swaptions | +3.31 | +0.33 |
| blackscholes | +2.99 | +1.30 |
| freqmine | +5.11 | +1.35 |
| bodytrack | +7.91 | +1.15 |
| 평균 (4앱) | +4.83 | +1.03 |

- int ALU bypass가 한 cycle 늘면 2%를 넘는다(4앱 모두). load-to-use 한 cycle은 1.4% 안이다.
- 잡음 바닥(같은 앱 두 run: 0.00 ~ 0.08%)보다 모두 크다.
- 그래서 1a를 쓰려면 exu는 bypass loop 밖의 부분만 늘리거나, bypass가 cycle 안에 남는다는 회로 근거가 필요하다. exu를 빼면(A12n) 열 이득이 기준에 겨우 닿는다(−1.01 K, WaFFLe −0.88 K).
- A10g + GDVFS의 −1.57%(5절)는 bypass가 그대로일 때의 값이다. bypass가 한 cycle 늘면 +3 ~ +8%가 더해져 순손실이다.

## 6. 남은 방향 (가장 가능성 있는 것부터)
1. **exu 안에서 bypass loop 밖만 키우기:** ROB, RF, FPU, IQ 일부, scheduler 표 같은 부분이다. 하위 블록 탐색에서 int ALU·MUL·IQ를 빼고 FPU·RF·ROB와 lsu·mmu·ren·router에만 주면, +0.5 mm²/tile에서 S 대비 −1.05 K다(대부분 ROB +0.35, mmu +0.15, `sub_grow_noalu_corr.json`). 이것을 block 모델 결과와 같은 기준으로 놓으려면 하위 블록 floorplan을 기준선으로 쓸지 먼저 정해야 한다. 근거는 McPAT 하위 면적, bus 위치, 조각 순서다. ROB 지연의 cycle 민감도는 IntAlu·load와 같은 방법(`--op-lat-add` 대신 commit/dispatch 지연)으로 잴 수 있다.
2. **A12n(lsu·mmu·router만)의 마무리:** mmu ×3과 router ×1.7의 지연(TLB 접근, router pipeline +1)을 같은 gem5 방법으로 잰다. 2% 안이면 A12n은 비용 기준을 확실히 통과한다. 열은 base에서 기준선(−1.01 K)에 있다.
3. **1a + GDVFS를 "같은 온도에서 더 빠름"으로 정리:** bypass를 건드리지 않는 변형(A12n 또는 1번)으로 5절의 gem5 쌍을 다시 돌린다. A10g의 −1.57%(18–36% 회수)가 그 변형에서도 남는지 본다.

## 7. bypass-safe 설계 (L2S_10): 단일 cycle loop 밖에만 면적을 준다

### 7.0 결론

**최종 설계 L2S_10:** exu를 McPAT 하위 유닛으로 나눈 floorplan에서 단일 cycle loop 밖의 유닛에만 tile당 +1.0 mm²를 준다. tile은 13.77 → 14.77 mm²(+7.3%), 다이는 223.9 → 239.9 mm²(+7.1%)다.

| 유닛 | 원래 mm² | 추가 mm²/tile | 새 mm² (배) | 다이 대비 추가 | loop 밖인 근거 (7.1절) |
| --- | --- | --- | --- | --- | --- |
| ROB | 0.173 | +0.40 | 0.573 (×3.31) | +2.86% | dispatch에서 쓰고 commit에서 읽는다. issue/bypass loop에 없다 |
| mmu (TLB) | 0.100 | +0.45 | 0.550 (×5.48) | +3.22% | L1 접근과 병렬인 load 경로다 |
| RF | 0.703 | +0.10 | 0.803 (×1.14) | +0.71% | issue 뒤 별도 read 단계다. bypass가 가린다 |
| router | 0.144 | +0.05 | 0.194 (×1.35) | +0.36% | NoC pipeline 단계다 |
| 사설 L2 | 1.431 | 0 | 0.715 × 2 띠 | 0 | 절반을 lsu 행과 exu 행 사이 띠로 옮겼다. lsu–exu 거리 +0.19 mm(load 경로) |
| int ALU, IQ, complex ALU | 0.154, 0.212, 0.115 | 0 | 그대로, 붙여 둠 | 0 | 단일 cycle loop라 고정했다 |
| FPU, lsu, ren, ifu, LLC | – | 0 | 그대로 | 0 | – |

| 항목 | 값 |
| --- | --- |
| 온도, 하위 유닛 기준(S0 대비) 8앱 Δpeak, 자기 정상 상태 | corr r0.10 / 0.14 / 0.15: −1.78 / −1.94 / −2.05 K. stock: −1.71 / −2.32 / −1.85 K. WaFFLe 위 corr r0.14 −1.92 K |
| 온도, 팀 block 기준 | corr r0.14 +0.14 K, stock r0.14 −1.39 K, stock r0.15 −1.07 K (S0 자체가 팀 block보다 corr +2.08, stock +0.93 K 뜨겁다) |
| 33 ms 창 | 자기 정상 상태와 0.01 ~ 0.23 K 차이이고 창 쪽이 조금 더 크다(corr r0.14 S0 대비 own −1.94, 창 −2.02 K; 가장 큰 차이는 WaFFLe stock r0.15 −1.72 / −1.95 K, `table_safe_full.md`) |
| GDVFS gem5, 팀 layout 대비 | 5앱 모두 빠르다: +0.88 ~ +2.61%, 평균 +1.97%. GDVFS 손실 회수 9 ~ 56% |
| 지연 상한(lrt: load/store +1, ROB commit +1, router 2) | GDVFS 5앱 +0.76 ~ +9.94%, 평균 +3.95%. dedup +2.88%. 2% 안은 swaptions뿐 |
| 순이득(이득 − 지연 상한) | −9.06 ~ +1.09%, 5앱 평균 −1.98% (+1% 이상은 swaptions뿐) |
| 판정 | **L2S_10 미달**: 지연 상한이 6앱 중 5앱에서 2%를 넘는다. 가장 가까운 설계 L2L_10(ROB·router 없이 load 경로만)은 하위 유닛 기준 온도 −1.45 K, 지연 상한 ≤ 1.35%로 기준을 채우지만, 팀 block 기준 온도(stock −0.83 K)와 GDVFS 순이득(L2L_10 gem5 실측, 5앱 평균 +0.45%)으로는 못 미친다(7.5, 7.7절) |

### 7.1 설계 규칙과 근거 (`scripts/safe.py`, `table_safe.md`, `safe_summary.json`)

**고정한 것:** int ALU, IQ(wakeup/select), complex ALU다. 면적을 바꾸지 않고, exu 행 안에서 붙여 둔다(순서 [FPU, RF, ROB, int ALU, IQ, MUL]의 뒤쪽 세 조각). 근거: wakeup/select와 bypass는 dependent 명령을 연속 cycle에 내보내려면 한 cycle에 끝나야 하는 loop이다(Palacharla, Jouppi, Smith, ISCA'97 "Complexity-effective superscalar processors"). 그래서 이 유닛이 커지거나 서로 멀어지면 바로 cycle 비용이 된다(5b절: int ALU +1 cycle은 +3.0 ~ +7.9%).

**면적을 줄 수 있는 유닛과 근거:**

| 유닛 | loop 밖인 이유 | 길어지면 늘어나는 것 |
| --- | --- | --- |
| ROB | dispatch에서 쓰고 commit에서 읽는다. issue/bypass loop에 들어가지 않는다 | commit 지연(`iewToCommitDelay`) |
| RF | issue 뒤 별도 read 단계다. 늘어난 단계는 bypass가 가린다(dependent 연속 실행은 유지) | pipeline 깊이(분기 예측 실패 비용) |
| FPU | 3–5 cycle pipelined 유닛이다(팀 FU pool: FloatAdd 3, FloatMult 5) | FP 연산 지연 |
| lsu | load-to-use 경로 | load 지연(5b절: +1 cycle은 +0.3 ~ +1.4%) |
| mmu(TLB) | L1 접근과 병렬인 load 경로 | load 지연 |
| router | NoC pipeline 단계 | hop 지연 |

**sub-unit floorplan:** exu를 McPAT 하위 유닛 6조각으로 나눴다(4절의 `subblock.py`와 같다. 순서만 루프 묶음이 붙도록 바꿨다). 기준 S0는 팀 block floorplan보다 corr r0.14에서 +2.08 K, stock r0.14에서 +0.93 K 뜨겁다(조각 밀도: int ALU·IQ·MUL 1.2–2.6 W/mm²).

**탐색 (+0.05 mm² 단위 greedy, corr r0.14 base, 목적함수 = S0 대비 8앱 평균):**

| 설계 | 추가 mm²/tile | 배분 (mm²) | dS corr r0.14 / r0.10 / r0.15 | WaFFLe 위 dS | dT (팀 block 대비) corr / stock r0.14 | block 모델 버전 corr r0.14 / stock r0.15 |
| --- | --- | --- | --- | --- | --- | --- |
| S0_05 | 0.5 | ROB 0.25, mmu 0.25 | −1.05 / −0.96 / −1.14 | −1.06 | +1.02 / −0.45 | −0.54 / −0.78 |
| S0_10 | 1.0 | ROB 0.45, mmu 0.45, RF 0.05, FPU 0.05 | −1.51 / −1.39 / −1.64 | −1.51 | +0.56 / −0.93 | −0.83 / −1.12 |
| **L2S_10** | 1.0 | ROB 0.40, mmu 0.45, RF 0.10, router 0.05 + L2 절반 띠 | **−1.94 / −1.80 / −2.09** | −1.93 | +0.14 / −1.50 | −0.93 / −1.25 |

- dS = 설계 − S0(둘 다 sub-unit), dT = 설계(sub-unit) − 팀 block 기준선. "block 모델 버전"은 같은 배분을 팀 block floorplan에 넣은 것이다(exu 전체가 고르게 커짐). 팀 모델은 exu 안을 구분하지 못하므로, 이 열은 "팀 모델로 보면" 값이다.
- bus 전력을 int ALU·MUL에 몰아도(`fu`) dS는 0.07–0.14 K 더 크다(`table_safe.md`).
- 면적은 대부분 ROB와 mmu로 간다. 둘 다 작고 밀도가 높은 조각이다(ROB 0.17 mm², 2.3 W/mm² stock; mmu 0.10 mm², 1.3 W/mm²).
- 열점은 그대로 루프 묶음(int ALU, IQ, MUL 조각)에 남는다. 그 조각들의 밀도는 건드리지 않았기 때문이다(`table_safe_full.md`). 그래서 이득은 이웃 조각과 행이 차가워져서 생긴다.

### 7.2 같이 쓰는 구조 변경 (2번 요구, `table_safe.md`)

| 구조 | 내용 | +0 mm² dS | +1.0 mm² dS (S0_10 대비 추가) | 비용 추정 | 판정 |
| --- | --- | --- | --- | --- | --- |
| CL | int ALU·IQ를 두 cluster로 나누고 그 사이에 RF·ROB | −0.36 | −2.08 (−0.57) | cluster 사이 bypass +1. ALU 2개만 +1인 근사(`--alu-slow 2`)를 돌렸지만 gem5 O3 `FUPool`은 op class마다 FU 중 가장 긴 지연 하나를 쓴다(`fu_pool.cc` `maxOpLatencies`). 그래서 이 run은 모든 int ALU +1과 같아졌다(bodytrack +7.91%, 5b절 IntAlu +1과 cycle 수까지 같다). 2개만 느린 경우는 gem5 수정·재빌드 없이는 잴 수 없다 | 넣지 않음 (+1.0 mm²에서 이득은 L2S보다 0.14 K 크지만, cluster 사이 bypass +1의 상한이 +3.0 ~ +7.9%다) |
| SW | RF·ROB를 반씩 루프 묶음 양옆에 | −0.22 | −1.84 (−0.33) | RF를 두 bank로 나누면 read 배선이 루프 묶음을 가로지른다. gem5 knob으로 재지 못했다(`issueToExecuteDelay`는 모든 dependent chain을 늘려 RF 단계 모델이 아니다, 7.3절) | 넣지 않음 (이득이 L2S보다 작고 비용을 못 잼) |
| L2S | 사설 L2 절반(0.72 mm²)을 lsu 행과 exu 행 사이의 띠로 | −0.67 | −1.94 (−0.43) | lsu–exu 거리 +0.19 mm(≈15 ps, cycle 333 ps의 4.5%)로 load 경로에 든다. 상한은 load +1 cycle(5b절 +0.3 ~ +1.4%). L2를 두 bank로 두는 것은 사설 L2에서 흔한 구성이다 | **넣음 → L2S_10** |

### 7.3 지연 민감도 (gem5, `table_delay.md`, `delay.json`)

- **처음 묶음("all"):** load +1, `iewToCommitDelay` +1(ROB), `issueToExecuteDelay` +1(RF), router 지연 2를 한 번에 넣었다. 13–28% 느려졌다. 끝까지 돌리지 않고 고정 cycle 창으로 쟀다(blackscholes +25.6, dedup +16.1, streamcluster +27.6, swaptions +13.5%; canneal −30.8%는 위상 잡음으로 본다). 창 방법은 끝난 run에서 확인했다(swaptions IntAlu+1: 창 +3.52% vs 전체 +3.31%, blackscholes +2.98% vs +2.99%).
- 원인은 `issueToExecuteDelay`로 본다. gem5 O3에서 이것은 issue와 execute 사이를 늘린다. dependent는 실행이 끝나야 깨므로 모든 chain이 한 cycle씩 길어진다(IntAlu +1을 모든 op에 준 것과 비슷하다). bypass가 가리는 RF read 단계의 모델이 아니다. 그래서 이 묶음은 버리고, RF(+0.10 mm², 길이 ×1.07, ≈5 ps)는 배선 지연 계산으로만 다뤘다.
- **최종 묶음("lrt"):** load/store +1(lsu, mmu, L2 띠), `iewToCommitDelay` +1(ROB), router 지연 2다.

시간 증가 %, GDVFS 없이 HF base 대비. 끝난 run은 ROI cycle 전체, "(창)"은 멈춘 run의 고정 cycle 창 값이다.

| 앱 | load +1 (l, 5b절) | load + ROB (lt) | load + router (lr) | load + ROB + router (lrt) | ROB 몫 (lt − l) | router 몫 (lrt − lt) |
| --- | --- | --- | --- | --- | --- | --- |
| swaptions | +0.33 | – | +0.52 | +0.76 | – | – |
| blackscholes | +1.30 | +3.36 | – | +3.39 | +2.06 | +0.03 |
| freqmine | +1.35 | – | +1.70 | +2.80 | – | – |
| bodytrack | +1.15 | +2.25 | +2.64 | +2.86 | +1.10 | +0.61 |
| streamcluster | +0.91 | +2.25 | – | +9.94 | +1.34 | +7.69 |
| dedup | −0.26 | +1.16 | – | +2.88 | +1.42 | +1.72 |
| canneal | – | – | – | −18.96 (창, 1466 기록) | – | – |

- 몫은 더해진다고 보고 뺀 값이다(같은 앱의 두 run 차이). 확인은 lr run이다: lr ≈ l + router 몫이면 더해진다.
- **lrt 상한은 6앱 중 swaptions만 2% 안이다.** 나머지는 +2.80 ~ +9.94%다.
- 가장 큰 몫은 앱에 따라 다르다. CPU 쪽 앱(blackscholes, bodytrack)은 ROB commit +1이 크다(+1.1 ~ +2.1). 메모리·NoC 쪽 앱(streamcluster, dedup)은 router 지연이 크다(+1.7 ~ +7.7).
- canneal은 "all" 묶음(−30.7%)과 같이 창 값이 크게 음수다. 위상 잡음으로 보고 판정에 쓰지 않았다. canneal은 GDVFS가 걸리지 않는다.
- 창 값은 끝까지 간 값과 크게 다를 수 있다: streamcluster lrt는 860 기록 창 +5.8%, 끝까지 +9.94%였다. 그래서 판정에는 끝난 run만 썼다.
- `--alu-slow 2`(CL)는 7.2절에 적었다(모든 int ALU +1과 같아져 +7.91%).

**배선 지연이 cycle의 몇 %인가:** 최적 repeater 배선은 길이당 지연이 거의 일정하다. 0.18 µm에서 약 55 ps/mm, 35 nm에서 약 80 ps/mm다(배선 scaling 문헌(escholarship), 아래 출처). 80 ps/mm와 3 GHz(333 ps)로 보면 다음과 같다.

| 유닛 | 면적 비 | 한 변 비 | 늘어난 길이 | 지연 | cycle 대비 |
| --- | --- | --- | --- | --- | --- |
| ROB | ×3.31 | ×1.82 | +0.34 mm | 27 ps | 8.2% |
| mmu | ×5.5 | ×2.35 | +0.43 mm | 34 ps | 10.2% |
| RF | ×1.14 | ×1.07 | +0.06 mm | 5 ps | 1.4% |
| router | ×1.35 | ×1.16 | +0.06 mm | 5 ps | 1.5% |
| L2 띠 (lsu–exu 거리) | – | – | +0.19 mm | 15 ps | 4.5% |

- 한 변 비가 1.1배 안쪽인 RF·router는 cycle의 2% 미만이다. 그래서 +1 cycle은 크게 과대한 상한이다.
- ROB·mmu는 1.8–2.4배라 8–10%다. 한 cycle보다 작지만, 그 경로에 여유가 없으면 단계 하나가 늘 수 있다. "lrt" 측정은 그 경우의 상한이다.
- load 경로에는 mmu(10%)와 L2 띠(4.5%)가 함께 놓인다. 합쳐도 cycle의 15%다.

### 7.4 gem5 GDVFS 쌍 (`table_gem5_safe.md`, `gem5_safe.json`)

조건: L2S_10은 sub-unit floorplan을 그대로 online 열 모델에 넣었다(`layout.install`, `p2_fs.py --layout`, 앱별 spec `layouts/gen/L2S_10_<app>_stock.json`). 시작 상태는 그 floorplan의 GDVFS 상태다(`emu_layout.py` 15회. 0.5–1.9 K 진동이 남아 0.2 K 규칙에는 닿지 않았고, 마지막 상태를 썼다). team 쪽은 5절 run을 다시 썼고, streamcluster만 새로 돌렸다(같은 방식). 나머지 조건(바이너리, checkpoint, r 0.15, stock, LRU, 74.5 °C)은 5절과 같다.

| 앱 | cycles vs HF base %: team / L2S_10 | L2S_10 이득 % | 회수 % | 낮은 동작점 %: team / L2S_10 (예측) | peak 시간 평균 °C: team / L2S_10 | 같은 앱 A10g 이득 % (5절) |
| --- | --- | --- | --- | --- | --- | --- |
| swaptions | +7.29 / +5.30 | +1.85 | 27 | 62.8 / 46.3 (49.3 / 37.8) | 74.70 / 74.68 | +1.37 |
| blackscholes | +9.42 / +7.17 | +2.06 | 24 | 29.5 / 18.0 (29.5 / 17.9) | 74.58 / 74.57 | +1.53 |
| freqmine | +8.57 / +5.91 | +2.45 | 31 | 61.7 / 43.7 (48.8 / 36.4) | 74.68 / 74.65 | +1.71 |
| bodytrack | +4.86 / +2.12 | +2.61 | 56 | 19.6 / 8.7 (18.8 / 8.6) | 74.11 / 74.12 | +1.68 |
| streamcluster | +10.29 / +9.32 | +0.88 | 9 | 37.3 / 27.8 (42.8 / 30.7) | 74.59 / 74.55 | – |
| 평균 | | +1.97 (5앱), +2.24 (4앱) | | | | +1.57 (4앱) |

- 이득 = 1 − L2S_10 cycles / team cycles(같은 일, ROI ticks / 333). 회수 = team이 HF base보다 잃은 cycle 중 되찾은 몫이다. 10 run 모두 rc=0이다(team 4개는 5절 run, streamcluster team은 새 run).
- **L2S_10 floorplan에서 GDVFS run이 5앱 모두 빠르다.** 같은 4앱에서 A10g(+1.37 ~ +1.71%)보다 크다(+1.85 ~ +2.61%). L2S_10은 다이 +7.1%로 A10g(+7.3%)와 면적이 같고, exu 중 bypass loop는 건드리지 않았다.
- 잡음 바닥(같은 앱 run 두 개: 0.00 ~ 0.08%, c6_gating 4절)보다 streamcluster(+0.88%)도 11배 크다.
- 온도는 두 floorplan이 같다(peak 시간 평균 차 ≤ 0.04 K). GDVFS가 74.5 °C에 잡고 있으므로 이득은 시간으로 나온다.
- streamcluster는 낮은 동작점 시간이 37.3 → 27.8%로 줄었는데 cycle 이득은 0.88%(회수 9%)뿐이다. 다른 4앱은 낮은 동작점 시간 감소 몫에 비해 회수가 24 ~ 56%다. 원인은 확인하지 않았다.
- **예측과 실측:** 낮은 동작점 시간의 상대 감소는 gem5 / 에뮬레이션이 swaptions −26 / −23%, blackscholes −39 / −39%, freqmine −29 / −25%, bodytrack −56 / −54%, streamcluster −25 / −28%다. blackscholes·bodytrack은 절대값도 0.1 %p 안에서 맞는다. swaptions·freqmine은 gem5 쪽 절대값이 7 ~ 13 %p 크다. 5절과 c6_gating 설계 B에서 같은 두 앱에서 본 차이와 같다. 에뮬레이션 시작 상태는 15회 반복 뒤에도 0.5 ~ 1.9 K 진동이 남았지만, 상대 감소는 그 영향을 받지 않았다.
- 모델 차이: online GDVFS는 L2S_10에서 하위 유닛 floorplan을, team에서 block floorplan을 읽는다. 하위 유닛 모델은 같은 전력에서 더 뜨겁게 본다(S0 − team: stock r0.15 +0.78 K). 그러니 이 비교는 L2S_10 쪽에 불리한 쪽이다.

### 7.5 가장 가까운 설계: ROB와 router를 빼고 load 경로만 (`table_safe.md`, `table_gem5_L2L_10.md`, `table_gem5_L2M_10.md`)

L2S_10의 지연 상한은 ROB commit +1(CPU 쪽 앱)과 router +1(메모리·NoC 쪽 앱)이 대부분이다(7.3절). 그래서 같은 +1.0 mm²를 ROB 없이 다시 배분했다(greedy, corr r0.14 base, L2 띠는 그대로).

| 설계 | 배분 (mm²/tile) | dS corr r0.10 / 0.14 / 0.15 | stock r0.14 | WaFFLe corr r0.14 | dT 팀 block corr / stock r0.14 | 지연 상한 |
| --- | --- | --- | --- | --- | --- | --- |
| L2S_10 | ROB 0.40, mmu 0.45, RF 0.10, router 0.05 | −1.80 / −1.94 / −2.09 | −2.41 | −1.93 | +0.14 / −1.50 | lrt |
| L2M_10 | mmu 0.45, FPU 0.30, RF 0.15, router 0.10 | −1.32 / −1.46 / −1.59 | −1.82 | −1.41 | +0.62 / −0.91 | lr |
| **L2L_10** | mmu 0.45, FPU 0.40, RF 0.15 | −1.33 / −1.45 / −1.58 | −1.75 | −1.40 | +0.63 / −0.83 | l |
| L2N_10 | FPU 0.45, router 0.30, RF 0.25 | −0.97 / −1.06 / −1.17 | −1.39 | −1.01 | +1.01 / −0.47 | router만 |
| S0N_10 | FPU 0.65, RF 0.25, router 0.10 (L2 띠 없음) | −0.49 / −0.56 / −0.64 | −0.65 | −0.53 | +1.51 / +0.27 | router만 |

- screening(자기 정상 상태) 값이다. L2S_10은 전체 loop와 0.00 ~ 0.09 K 안으로 맞았다(corr r0.14 둘 다 −1.94, stock r0.14 −2.41 / −2.32 K, `table_safe_full.md`).
- router 0.10 mm²는 열에 거의 기여하지 않는다(L2M_10 −1.46 vs L2L_10 −1.45 K). 그래서 L2L_10이 같은 열 이득에 지연 상한이 가장 작다(load +1만: mmu ×5.5와 L2 띠가 load 경로).
- gem5 GDVFS 쌍은 L2M_10(L2L_10을 정하기 전에 시작)과 L2L_10 둘 다 돌렸다. 조건은 7.4절과 같다(LP=1, GDVFS 74.5 °C, r_convec 0.15 stock, `--layout`, 앱별 spec `layouts/gen/L2L_10_<app>_stock.json`). L2L_10 시작 상태는 그 floorplan의 GDVFS 에뮬레이션 15회의 마지막 상태다(`run_L2_emu.sh`, `jobs_batch8.txt`). team 쪽은 7.4절 run을 다시 썼다. L2L_10 5 run 모두 rc=0이다.
- 에뮬레이션 예측(낮은 동작점 시간, team → L2M_10 / L2L_10): swaptions 49.3 → 39.3 / 39.5, blackscholes 29.5 → 19.3 / 19.5, freqmine 48.8 → 38.1 / 38.3, bodytrack 18.8 → 9.8 / 9.9, streamcluster 42.8 → 32.2 / 32.6%.
- 순이득 = GDVFS 이득 − 그 설계의 지연 상한(L2M_10 = lr, L2L_10 = l). l은 swaptions·blackscholes·freqmine·bodytrack이 5b절 `wire.json` ld1, streamcluster·dedup이 7.3절 `delay.json` l이다.

| 앱 | L2L_10 이득 % | 회수 % | 낮은 동작점 %: team / L2L_10 (예측) | l % | L2L_10 순이득 % | L2M_10 이득 % (회수 %) | lr % | L2M_10 순이득 % | 이전 L2L_10 순이득 추정 % (L2M_10 이득 − l) | 실측 − 추정 %p |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| swaptions | +1.61 | 24 | 62.8 / 48.4 (49.3 / 39.5) | +0.33 | +1.28 | +1.65 (24) | +0.52 | +1.13 | +1.32 | −0.04 |
| blackscholes | +1.42 | 16 | 29.5 / 19.5 (29.5 / 19.5) | +1.30 | +0.12 | +1.67 (19) | – | – | +0.37 | −0.25 |
| freqmine | +2.15 | 27 | 61.7 / 46.1 (48.8 / 38.3) | +1.35 | +0.80 | +2.18 (28) | +1.70 | +0.48 | +0.83 | −0.03 |
| bodytrack | +2.34 | 50 | 19.6 / 10.1 (18.8 / 9.9) | +1.15 | +1.19 | +2.24 (48) | +2.64 | −0.40 | +1.09 | +0.10 |
| streamcluster | −0.22 | −2 | 37.3 / 29.5 (42.8 / 32.6) | +0.91 | −1.13 | +0.31 (3) | – | – | −0.60 | −0.53 |
| 평균 (5앱) | +1.46 | | | +1.00 | +0.45 | +1.61 | | | +0.60 | −0.15 |
| dedup (GDVFS 없음) | – | – | – | −0.26 | +0.26 (지연 비용 −0.26) | – | – | – | – | – |

- **L2L_10 실측 GDVFS 이득은 +1.46%(5앱 평균), L2M_10 값으로 추정했던 +1.61%보다 0.15 %p 작다.** 4앱(swaptions, blackscholes, freqmine, bodytrack)은 +1.42 ~ +2.34%로 L2M_10과 −0.26 ~ +0.10 %p 차이다. streamcluster는 −0.22%로 team보다 느리다(L2M_10 +0.31%). 낮은 동작점 시간은 37.3 → 29.5%로 줄었는데 cycle은 늘었다. 원인은 확인하지 않았다. 차이 0.53 %p는 잡음 바닥(0.00 ~ 0.08%)의 6배 이상이다.
- peak 시간 평균 온도는 team과 L2L_10이 0.07 K 안이다(GDVFS가 74.5 °C에 잡는다).
- 순이득은 5앱 평균 +0.45%(추정 +0.60%)다. +1% 이상은 swaptions(+1.28)와 bodytrack(+1.19%) 두 앱이다.

### 7.6 재검토

- **예측과 실측:** 에뮬레이션의 낮은 동작점 시간 상대 감소는 gem5와 4 %p 안에서 맞는다(L2S_10 5앱, L2M_10 5앱, L2L_10 5앱: gem5 / 에뮬레이션 −23 / −20, −34 / −34, −25 / −22, −48 / −48, −21 / −24%). 절대값은 blackscholes·bodytrack이 0.1 %p 안이고, swaptions·freqmine은 gem5가 7 ~ 13 %p 크다. 5절(A10g), c6_gating 설계 B와 같은 앱에서 같은 방향이다.
- **A10g(5절)와:** 같은 4앱에서 GDVFS 이득은 A10g +1.37 ~ +1.71%, L2S_10 +1.85 ~ +2.61%, L2M_10 +1.65 ~ +2.24 (평균 +1.93)%, L2L_10 +1.42 ~ +2.34 (평균 +1.88)%다. gem5 조건(stock r0.15)의 팀 block 대비 자기 정상 상태 dT는 A10g −1.21, L2S_10 −1.07 K로 A10g가 더 크다. 이득 순서와 다르다. 두 값은 온도를 다르게 읽는다: dT는 하위 유닛 조각 중 가장 뜨거운 조각의 peak이고, online GDVFS는 나눈 블록을 조각 전력 가중 평균으로 읽는다(`layout.install`). 이득 순서의 원인은 확인하지 않았다. 부호는 모두 같다(세 설계 모두 팀 layout보다 GDVFS가 덜 걸린다).
- **잡음 바닥:** 같은 앱 run 두 개의 cycle 차는 0.00 ~ 0.08%다(c6_gating 4절). GDVFS 이득(L2S_10 +0.88 ~ +2.61%, L2M_10 +0.31 ~ +2.24%, L2L_10 −0.22 ~ +2.34%)과 지연 run(절대값 +0.26 ~ +9.94%)은 모두 그보다 크다(절대값이 가장 작은 L2L_10 streamcluster −0.22%도 3배). dedup l −0.26%는 load +1에서 오히려 빨라진 값이고 바닥의 3배다. canneal 창 값(−19 ~ −31%)과 dedup lt 창 값(+13 ~ +30% → 끝까지 +1.16%)은 그 바닥을 크게 넘는 위상 잡음이다. 창 값은 판정에 쓰지 않았다.
- **지연 몫은 더해지지 않는다:** bodytrack은 l +1.15, lt +2.25, lr +2.64, lrt +2.86%다. router +1은 load만 있을 때 +1.49, ROB까지 있을 때 +0.61 %p다. 그래서 설계마다 그 설계의 묶음을 직접 쟀다(L2S_10 = lrt, L2M_10 = lr, L2L_10 = l).
- **+1 cycle은 상한이다:** 배선 계산(7.3절)으로는 ROB ×3.3이 cycle의 8.2%, mmu ×5.5가 10.2%, router ×1.35가 1.5%다. 경로에 여유가 있으면 한 cycle도 늘지 않는다. 그 경우 지연 비용은 0이고 L2S_10의 순이득은 GDVFS 이득 그대로(+0.88 ~ +2.61%)다. 회로 수준 timing 없이는 둘 사이 어디인지 정할 수 없다.
- **온도 기준 두 가지:** 하위 유닛 기준 S0는 팀 block 모델보다 corr에서 +2.08 K, stock에서 +0.93 K 뜨겁다(exu 안 int ALU·IQ·MUL 조각이 1.2 ~ 2.6 W/mm²). 같은 설계의 Δ는 S0 대비로 재야 공정하다. 팀 block 기준 dT는 "팀 모델보다 해상도를 높이면 생기는 상승"까지 포함한 값이다.
- **CL 비용은 gem5로 잴 수 없었다:** `--alu-slow`가 FUPool 구조 때문에 모든 int ALU +1과 같아졌다(7.2절).
- **gem5 쌍의 모델 차이:** L2S_10·L2M_10·L2L_10 run은 하위 유닛 floorplan을, team run은 block floorplan을 online 열 모델로 쓴다. 하위 유닛 모델이 같은 전력에서 더 뜨겁게 보므로 이 비교는 새 설계에 불리한 쪽이다.

### 7.7 판정

기준: (온도 Δpeak ≤ −1.0 K 또는 GDVFS 순이득 ≥ +1%) 그리고 지연 비용을 넣은 성능 비용 ≤ 2%. 지연 비용은 늘린 유닛마다 +1 cycle인 상한(gem5)이다.

| 설계 | 온도: S0 대비 / 팀 block 대비 (corr r0.14, stock r0.14) | GDVFS 이득 (5앱) | 지연 상한 (6앱) | 순이득 (GDVFS 5앱) | 판정 |
| --- | --- | --- | --- | --- | --- |
| L2S_10 | −1.94, −2.32 / +0.14, −1.39 K (전체 loop) | +0.88 ~ +2.61%, 평균 +1.97% | lrt +0.76 ~ +9.94% (2% 안 1앱) | −9.06 ~ +1.09%, 평균 −1.98% | **미달**: 온도는 S0 기준으로 넘지만 지연 상한이 5앱에서 2%를 넘는다 |
| L2M_10 | −1.46, −1.82 / +0.62, −0.91 K (screening) | +0.31 ~ +2.24%, 평균 +1.61% | lr +0.52 ~ +2.64% (3앱) | −0.40 ~ +1.13% (3앱) | 미달: bodytrack lr +2.64% |
| **L2L_10** | −1.45, −1.75 / +0.63, −0.83 K (screening) | −0.22 ~ +2.34%, 평균 +1.46% (gem5 실측) | l −0.26 ~ +1.35% (6앱) | −1.13 ~ +1.28%, 평균 +0.45% | **하위 유닛 기준 충족, 팀 block 기준 미달**: 온도 −1.45 K, 지연 상한 ≤ 1.35%. 팀 block 기준이면 stock −0.83 K(0.17 K 부족), 순이득 평균 +0.45%(0.55 %p 부족) |

- **L2S_10(이번 설계)은 기준에 못 미친다.** 하위 유닛 기준 온도(−1.94 K)와 GDVFS 이득(+1.97%)은 기준을 넘지만, ROB ×3.3과 router 지연을 +1 cycle로 잡으면 6앱 중 5앱이 2%를 넘는다(+2.80 ~ +9.94%). 지연이 cycle 안에 숨으면(배선 계산: ROB 8.2%, mmu 10.2%, router 1.5% of cycle) 비용은 0이고 기준을 넘는다. 둘 중 어느 쪽인지는 회로 timing 없이 정할 수 없다.
- **가장 가까운 설계는 L2L_10이다**(L2 띠 + mmu 0.45, FPU 0.40, RF 0.15 mm²/tile, 다이 +7.1%). 하위 유닛 기준 온도는 −1.45 K(corr r0.14; r0.10 −1.33, r0.15 −1.58, stock −1.75, WaFFLe 위 −1.40 K)로 −1.0 K를 넘고, 지연 상한은 load +1만이라 6앱 모두 2% 안(−0.26 ~ +1.35%)이다. 그래서 "온도 −1.0 K 이상 그리고 성능 비용 2% 이하"는 하위 유닛 기준에서 충족한다. 팀 block 기준 온도로는 corr +0.63 K, stock −0.83 K로 −1.0 K에 0.17 K 모자란다. GDVFS 이득은 L2L_10 gem5 실측으로 5앱 평균 +1.46%(−0.22 ~ +2.34%)이고, 순이득은 5앱 평균 +0.45%(swaptions +1.28, bodytrack +1.19, freqmine +0.80, blackscholes +0.12, streamcluster −1.13%)로 +1%에 0.55 %p 모자란다. L2M_10 이득으로 추정했던 +0.60%보다 0.15 %p 작고, 차이의 대부분은 streamcluster(−0.53 %p)와 blackscholes(−0.25 %p)다. 다이 면적 +7.1%는 성능 비용에 넣지 않았다.
- 팀 block 기준 온도로는 어느 설계도 corr에서 −1.0 K에 닿지 않는다(L2S_10 +0.14, L2L_10 +0.63 K). 하위 유닛 모델이 exu 안 열점을 보여 기준선 자체가 +2.08 K 올라가기 때문이다(7.6절).

출처: 배선 지연 scaling — [Ho/Horowitz 계열 정리, escholarship](https://escholarship.org/content/qt9sf895pj/qt9sf895pj.pdf); loop 근거 — Palacharla, Jouppi, Smith, "Complexity-Effective Superscalar Processors", ISCA 1997.

## 파일
- 표: `table_full.md`(전체 loop 요약), `table_full_apps.md`(앱별, 열점 이동), `table_screen_area.md`, `table_screen_layout.md`, `table_search.md`, `table_perm_ways.md`, `table_emu_gdvfs.md`, `table_gem5.md`, `table_wire.md`, `table_neigh_*.md`, `table_subblock.md`, `table_subsearch.md`; 7절: `table_safe.md`(screening, 설계 전부), `table_safe_full.md`(L2S_10 전체 loop), `table_delay.md`(지연 run), `table_gem5_safe.md`(L2S_10 GDVFS 쌍), `table_gem5_L2M_10.md`(L2M_10 GDVFS 쌍), `table_gem5_L2L_10.md`(L2L_10 GDVFS 쌍)
- 요약 json: `subblock.json`(하위 블록 확인), `sub_grow_corr.json`·`subrobust.json`(하위 블록 탐색·민감도), `summary.json`(전체 loop run별·평균), `screen_summary.json`(screening 평균·앱별, 탐색 경로, 배치, bank); 7절: `safe_summary.json`, `safe_full.json`, `delay.json`, `gem5_safe.json`, `gem5_L2M_10.json`, `gem5_L2L_10.json`, `safe_nodelay_search.json`·`safe_norob_search.json`·`safe_load_search.json`(제한 greedy 경로)
- `layouts/*.json`(spec), `flp/*.flp`, `variants/*.json`(screening 변형 목록; 7절 `safe_designs.json`, `safe_nodelay.json`, `safe_norob.json`), `layouts/gen/<design>_<app>_<bl>.json`(앱별 하위 유닛 spec), `jobs_*.txt`
- `scripts/`: `layout.py`, `lin.py`, `screen.py`, `summ_screen.py`, `search_layout.py`, `perm_bound.py`, `neigh_table.py`, `bound_layout.py`, `runs.sh`, `launch.sh`, `make_tables.py`, `make_screen_tables.py`, `emu_layout.py`, `subblock.py`, `subsearch.py`, `subrobust.py`, `run_L.sh`, `queue_L.sh`, `post_L.py`, `run_W.sh`, `queue_W.sh`, `post_W.py`; 7절: `safe.py`, `summ_safe.py`, `gen_safe_specs.py`, `make_safe_full.py`, `run_L2.sh`, `run_L2_after_emu.sh`, `run_L2_emu.sh`(에뮬레이션 시작 상태 → GDVFS run), `run_D.sh`, `post_D.py`, `post_L2.py`(design·지연 tag 인자), `queue_any.sh`, `fill_any.sh`(gem5.opt 수 기준 slot 채우기)
- 팀 코드 변경(이 브랜치만, 옵션을 안 주면 동작 같음): `problem2/gem5/p2_fs.py --layout`, `--op-lat-add`(`p2_core.configure_core(op_lat_add=)`), `--o3-delay`, `--alu-slow`(FUPool 구조상 모든 IntAlu +1과 같음, docstring에 적음), `--router-latency`

PC1 원본(커밋 안 함, `~/projects/swe3021-toolchain/p2check/layout_bound/`):

| 경로 | 내용 |
| --- | --- |
| `work/<app>_<pol>/<bl>_r<r>/<layout>/` | 전체 loop 출력(bound json, ptrace, ttrace) |
| `screen/*.jsonl` | screening 원본(3.4 MB) |
| `search/` | 탐색 기록 |
| `R/R_<r>.json` | R 행렬 |
| `emu/`, `emu.log` | GDVFS 에뮬레이션 |
| `runs_L/`, `runs_W/`, `runs_D/` | gem5 run (GDVFS 쌍, 배선 지연, 7절 지연 묶음) |
| `safe/` | 7절 screening 원본(`eval*.jsonl`, `search_*.json`) |
| `killed_20261214/` | PC 재시작으로 멈춘 run 5개(쓰지 않음) |
| `repoX/`, `repoY/` | 7절 지연 run(4e397f9)·GDVFS 쌍(bc9648e + L2M_10·L2L_10 spec) 사본 |
| `repoW/` | 배선 지연 run이 쓰는 사본(67b19bd) |
| `repo/` | gem5 run이 쓰는 이 브랜치 사본(82d2e40 + layouts) |
| `runs.log` | 전체 loop 기록 |
