# combine_team: L2L_10과 팀 개선안의 결합 조사 (gem5 없이)

owner 연구 노트(팀 보고서 문장 아님). 2026-12-16 조사. gem5 run과 gem5 재빌드는 하지 않았다. HotSpot 후처리(screening, GDVFS 에뮬레이션)만 돌렸다.

## 1. 팀 개선안 목록 (2026-12-16 `git fetch origin --prune` 기준)

본 곳: `git branch -r`(origin/main, origin/shadow-tag-drowsy-llc-l2, origin/tapetapetap/core-hotspot-thermal-gain), main 커밋 21개 전부, `gh pr list -R Promms/swe3021-multicore-thermal --state all`(PR 0개), `gh issue list`(0개), owner 바탕화면 "멀티코어컴퓨팅 과제"(카톡 txt 1개, 스크린샷 2장), HF dataset `seunghaLee/swe3021-p2-inputs`(revision 49df514, 2026-12-06 이후 갱신 없음).

| # | 개선안 | 무엇을 바꾸나 | 구현 위치 | 결과 숫자 | 완성도 |
| --- | --- | --- | --- | --- | --- |
| T1 | **cb-drowsy** (Shadow-tag Cost-Benefit Drowsy LLC+L2) | LLC bank와 private L2의 세트마다 최근 k개 줄만 깨어 있고 나머지는 데이터를 지닌 채 drowsy 전압(R = 0.48/1.12)으로 잔다. 깨움 1 cycle. k는 2M cycle마다 shadow tag의 LRU 위치별 hit로 고른다. way 끄기 규칙(cb2, l2 gate)은 기록만(`--no-way-close`). FG-DVFS 없음, GDVFS 없음 | branch `origin/shadow-tag-drowsy-llc-l2` 커밋 e65c139 (Promms, 2026-12-13): `problem2/drowsy_policy.py`, `waffle_cb_policy.py`, `l2_gate_policy.py`, `p2_thermal.py`(drowsy·L2·line gating 전력), `p2_fs.py`(+317줄), `mesi_three_level_mesh.py`, gem5 패치 `p2-shadow-tag-drowsy.patch`(2318줄, SLICC 프로토콜·CacheMemory 변경), `run_compare.sh` 실행 종류 `cb-drowsy` | 8앱, base 대비(r_convec 0.14, 자기 정상 상태, `results/P2_CB_DROWSY.md`): 최고 온도 평균 −1.29 K(−0.25 ~ −2.31), 평균 온도 −1.33 K, 칩 전력 −5.84%, 에너지 −6.52%, cycles −0.72%(dedup −5.98% 제외하면 −0.06 ~ +0.20%) | 코드 + 8앱 run 있음. main에 merge 안 됨, PR 없음. run 출력(power.txt.gz, waffle.json)은 PC1에도 HF에도 없다 |
| T2 | directory로 코어 P-state/C-state 정하기 (유영준, 카톡 2026-12-06 "WaFFLe 개선 가설 3") | LLC directory 정보(공유자, 전달, 무효화)로 코어 V/F·C-state 결정 | 없음 (claude.ai artifact 링크만, 저장소·브랜치에 코드 없음) | 없음 | 아이디어 단계. 가설 1·2는 어디에도 없다 |
| (기준) | main: GDP(P1/P2/GDVFS), WaFFLe(ws, fgdvfs, waffle), LoopPoint 구간, gem5 수정 패치 15개 | 과제 기준선 | `problem2/` | `results/P2_BASE_WS_WAFFLE.md` 8앱: ws −0.53 K, waffle −0.79 K(최고 온도) | merge됨. 개선안이 아니라 비교 기준 |

- 팀의 주력 개선안: 남아 있는 개선안 브랜치는 cb-drowsy 하나이고, 그 브랜치의 README가 "이 브랜치의 제안"으로 적는다. 카톡 기록(12-05, 12-06)에는 주력 결정이 없다(12-06 이후 기록 없음).
- 팀 cb-drowsy 결과의 측정 조건은 owner L2L_10과 다르다: LoopPoint 구간(LP=1), main 15 패치 + drowsy 패치 바이너리, r_convec 0.14, GDVFS 없음, 실행마다 자기 정상 상태. owner L2L_10의 gem5 쌍은 main 14 패치(`o3-interrupt-taken-twice.patch` 없음) + c6 패치 바이너리, GDVFS 74.5 °C, r 0.15 stock이다.

## 2. 결합 가능성

### 2.1 T1 cb-drowsy × L2L_10

**물리:** 서로 다른 곳을 겨냥한다. cb-drowsy는 LLC bank와 private L2의 누설(캐시 데이터 배열)을 줄이고, L2L_10은 core 블록(mmu, FPU, RF)의 밀도를 낮추고 private L2 절반을 lsu 행과 exu 행 사이 띠로 옮긴다. 겹치는 곳은 private L2 하나다: L2L_10에서 L2 절반이 열점 행 사이에 있으므로 L2 누설을 줄이면 그 띠가 더 차가워진다. screening(3절)에서 두 효과는 거의 더해진다(겹침 +0.04 ~ +0.11 K, 합의 5% 안).

GDVFS 여유: cb-drowsy는 칩 전력을 2.5 ~ 4.9 W 줄여 core 열점도 0.5 ~ 2.3 K 낮춘다(stock r0.14). 그래서 cb-drowsy만으로도 GDVFS 낮은 동작점 시간이 준다(4절). 두 개선안이 같은 "GDVFS 여유"를 나눠 갖는 셈이라, GDVFS 이득 쪽에서는 단순 합보다 작을 수 있다(4절 에뮬레이션).

**코드:**
- `git merge-tree HEAD origin/shadow-tag-drowsy-llc-l2`: 충돌 2파일. `problem2/gem5/p2_fs.py`(cache hierarchy 생성 인자 한 곳: owner `router_latency=` vs 팀 drowsy 인자들, 둘 다 넣으면 됨), `problem2/p2_thermal.py`(상수 블록, `interval_power` 시그니처·docstring·L2 누설 줄: owner C6 `gated=` vs 팀 `l2_ways_off`, `llc_sleeping` 등, 둘 다 넣으면 됨). `run_compare.sh`는 자동 merge. 손 작업 1시간 안쪽으로 본다.
- owner `--layout`은 python 쪽(p2_fs.py → `layout.install`이 p2_thermal floorplan을 바꿈)이라 gem5 재빌드가 필요 없다. 지연 knob(`--op-lat-add`, `p2_core.py`)도 python이다.
- **gem5 바이너리:** cb-drowsy는 main 15 패치 + `p2-shadow-tag-drowsy.patch`(SLICC 프로토콜 변경 포함) 빌드가 필요하다. PC1의 `gem5`, `gem5-p2`(2026-12-05), `gem5-c6`(2026-12-10) 어디에도 drowsy 코드가 없다(`src/mem`에 drowsy 없음). 결합 gem5 run에는 재빌드가 필요하다.
- **online GDVFS가 drowsy를 보지 못한다(팀 코드 그대로면):** 팀 브랜치 `p2_fs.py`의 `gdvfs_step()`은 `stepper.step(stats, routers, bank_on, levels)`만 부르고 `llc_sleeping`, `l2_sleeping`, `ways_off` 등을 넘기지 않는다. 또 기록 loop에서 `gdvfs_step()`이 `waffle_record()`보다 먼저 불린다(팀 브랜치 p2_fs.py 927–930줄 부근). 그래서 `--gdvfs`와 cb-drowsy를 같이 켜면 gem5는 돌지만, GDVFS가 읽는 온도에는 drowsy 누설 절감이 빠진다. 결합 GDVFS run을 하려면 순서를 바꾸고 그 기록의 sleeping 수를 넘기는 수정이 필요하다(수십 줄). 끝난 뒤 `p2_thermal.replay`는 sleeping을 반영하므로 replay 온도와 online 온도가 어긋난다.
- 옵션 충돌은 없다: `--gdvfs`는 `--fg-dvfs`와만 배타이고, cb-drowsy는 `--fg-dvfs`를 쓰지 않는다.

**측정 틀 두 가지:**
- (a) 팀 틀(GDVFS 없음, 온도·전력·에너지 비교): floorplan은 cycle을 바꾸지 않는다(load +1 지연 상한 제외). 그래서 팀 cb-drowsy run의 전력 기록을 L2L_10 floorplan으로 HotSpot replay하면 gem5 없이 결과가 나온다. 필요한 것은 팀 run 출력(power.txt.gz, waffle.json, 구간 파일)뿐이다.
- (b) owner 틀(GDVFS 74.5 °C, 성능 비교): gem5 run이 필요하고, 위의 재빌드와 online GDVFS 수정이 필요하다.

### 2.2 T2 directory P/C-state × L2L_10

코드와 결과가 없어 결합을 판단할 수 없다. 겨냥하는 것(코어 V/F·C-state 결정)은 GDVFS 쪽이라, 생긴다면 L2L_10의 GDVFS 여유와 같은 자리를 다툰다.

### 2.3 main WaFFLe(ws/waffle) × L2L_10 (참고, 개선안 아님)

이미 `layout_bound` 7.5절에 있다: WaFFLe 위 L2L_10 −1.40 K(corr r0.14, S0 기준), base 위 −1.45 K. 더해진다.

## 3. 상한 계산 1: 자기 정상 상태 온도 (screening, `scripts/combo.py`, `table_screen.md`, `combo.jsonl`)

**방법:**
- 기준선: HF base run 8앱(revision 49df514, `c6_gating/work/<app>_base/<bl>_r<r>/base/bound_base.json`, 수렴한 46개). layout_bound `lin.py` screening(블록 평균 전력, 선형 누설 되먹임, HotSpot block steady 고정점)을 그대로 썼다.
- cb-drowsy 적용: 팀 브랜치 `p2_thermal.interval_power`와 같은 식으로 블록 평균 전력에서 뺐다. 블록마다 `cut = 누설 × 데이터 몫 × (1 − R) × s`. 데이터 몫은 LLC 1 − TAG_SHARE(36/548), L2 1 − L2_TAG_SHARE(35/547), R = 0.48/1.12. s = 자는 줄 비율(모든 bank와 L2에 같게). 그 블록의 누설 기울기도 같은 비율로 줄였다. 깨움 에너지(줄당 0.177 nJ)는 넣지 않았다(이득 쪽으로 치우침).
- s 보정: 앱마다 팀 floorplan, stock r0.14에서 칩 전력 비(누설 되먹임 포함)가 팀 측정 cb-drowsy/base 칩 전력 비와 같아지도록 s를 골랐다(`calib.json`). s = 0.34(streamcluster) ~ 0.65(blackscholes, fluidanimate). s = 1(모든 줄이 잠)은 `+Dmax` 열에 따로 적었다.
- **보정 확인:** 이렇게 만든 cb-drowsy 단독 Δpeak(stock r0.14, 팀 floorplan)과 팀 측정 Δ최고 온도(자기 정상 상태, r0.14):

| 앱 | 이 screening | 팀 측정 |
| --- | ---: | ---: |
| bodytrack | −1.10 | −1.07 |
| streamcluster | −1.02 | −1.04 |
| fluidanimate | −0.85 | −0.94 |
| freqmine | −2.33 | −2.31 |
| canneal | −0.98 | −0.98 |
| blackscholes | −1.51 | −1.50 |
| dedup | −0.53 | −0.25 |
| swaptions | −2.21 | −2.19 |
| 평균 | −1.32 | −1.29 |

  dedup만 0.28 K 다르다(팀 dedup cb-drowsy run은 cycles −5.98%로 실행 자체가 다르다). 나머지 7앱은 0.09 K 안이다.
- L2L_10 단독도 layout_bound 값과 같다(stock r0.14 −0.83, corr r0.14 +0.63, S0 대비 corr −1.45 / stock −1.75 K).
- floorplan: team = 팀 block 모델, S0 = exu 하위 유닛(safe.py), L2L_10 = safe.py struct L2S + mmu 0.45, FPU 0.40, RF 0.15 mm²/tile.

**결과 (8앱 평균, K, 팀 block floorplan·cb-drowsy 없음 대비; r0.15 stock은 6앱):**

| 기준 | D (cb-drowsy) | L2L_10 | L2L_10 + D | 합 (D + L2L_10) | 겹침 (결합 − 합) | L2L_10+D − D (cb-drowsy 위 L2L_10 몫) | D 상한 s=1 | L2L_10+D, s=1 | S0 대비 L2L_10 / L2L_10+D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| stock r0.10 | −0.65 | −0.37 | −0.97 | −1.01 | +0.04 | −0.32 | −1.16 | −1.46 | −1.22 / −1.82 |
| **stock r0.14** | −1.32 | −0.83 | **−2.05** | −2.15 | +0.10 | **−0.74** | −2.32 | −2.99 | −1.75 / −2.97 |
| stock r0.15 | −1.24 | −0.71 | −1.84 | −1.95 | +0.11 | −0.60 | −2.31 | −2.81 | −1.46 / −2.58 |
| corr r0.10 | −0.63 | +0.79 | +0.20 | +0.16 | +0.04 | +0.83 | −1.14 | −0.29 | −1.33 / −1.92 |
| corr r0.14 | −0.99 | +0.63 | −0.30 | −0.36 | +0.06 | +0.69 | −1.78 | −1.04 | −1.45 / −2.38 |
| corr r0.15 | −1.17 | +0.51 | −0.60 | −0.66 | +0.06 | +0.57 | −2.10 | −1.47 | −1.58 / −2.69 |

앱별 (stock r0.14, K, 팀 floorplan 대비; 괄호는 열점 블록):

| 앱 | s | 팀 peak °C | D | L2L_10 | L2L_10 + D | L2L_10+D − D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| blackscholes | 0.65 | 78.72 (ren) | −1.51 | −0.93 | −2.26 | −0.75 |
| bodytrack | 0.57 | 75.21 (ren) | −1.10 | −0.59 | −1.60 | −0.49 |
| canneal | 0.64 | 61.11 (router) | −0.98 | +0.11 | −0.69 | +0.29 |
| dedup | 0.41 | 68.39 (ren) | −0.53 | +0.12 | −0.41 | +0.12 |
| fluidanimate | 0.65 | 72.30 (ren) | −0.85 | +0.14 | −0.72 | +0.12 |
| freqmine | 0.56 | 83.55 (ren) | −2.33 | −1.72 | −3.92 | −1.59 |
| streamcluster | 0.34 | 80.18 (ren) | −1.02 | −1.80 | −2.72 | −1.70 |
| swaptions | 0.57 | 84.14 (ren) | −2.21 | −2.00 | −4.09 | −1.88 |

- **거의 더해진다.** 겹침은 +0.04 ~ +0.11 K(합의 5% 안)다. 두 개선안이 다른 블록의 전력을 다루기 때문이다.
- **팀 block 기준(stock r0.14)으로 결합은 −2.05 K다.** cb-drowsy 단독(−1.32)보다 0.74 K 더 낮다. 그러나 cb-drowsy를 새 기준선으로 보면 L2L_10이 더하는 몫은 −0.74 K로, owner 판정 기준(−1.0 K)에 못 미친다. 앱별로는 열점이 core(ren, exu)인 CPU 쪽 4앱(swaptions, freqmine, streamcluster, blackscholes)에서 −0.75 ~ −1.88 K이고, canneal·dedup·fluidanimate는 +0.12 ~ +0.29 K(나빠짐)다. 이 세 앱은 L2L_10 단독에서도 +0.11 ~ +0.14 K였다(하위 유닛으로 나누면 exu 조각이 열점이 되는 몫이 floorplan 이득보다 크다).
- **corr 회계에서는 L2L_10이 결합을 나쁘게 한다**(+0.57 ~ +0.83 K). 하위 유닛 floorplan 자체가 팀 block 모델보다 corr에서 +2.08 K 뜨겁게 보기 때문이다(layout_bound 7.6절). S0 기준(같은 해상도끼리)으로는 결합 −2.38 K(corr r0.14), −2.97 K(stock r0.14)다.
- s = 1(모든 줄 잠, 상한)에서도 순서는 같다: 결합 −2.99 K(stock r0.14).

**v2 정정 (2026-12-17, `calib_v2.json`, `combo_v2.jsonl`, `table_screen_v2.md`):** 위 v1 식은 캐시 누설 전체를 drowsy 대상으로 잡았다. 팀 모델은 way 하나가 LLC bank 누설의 (1 − 0.6128)/8, private L2 누설의 (1 − 0.8002)/4만 차지한다고 본다(16-way LLC 77%, 8-way L2 40%; `p2_thermal.WAY_LEAK`, `l2_gate_policy.L2_WAY_LEAK`). v2는 이 몫을 곱했다. s를 다시 보정하면 s = 0.51(streamcluster) ~ 0.99(blackscholes)이고 clip은 없다. 결과는 v1과 0.02 K 안이다: stock r0.14 D −1.31, L2L_10 −0.83, 결합 −2.04, 겹침 +0.11, cb-drowsy 위 L2L_10 몫 −0.72 K(v1 −1.32, −0.83, −2.05, +0.10, −0.74). corr r0.14 결합 −0.29, 몫 +0.70 K. 달라지는 것은 s = 1 상한뿐이다(D −1.58, 결합 −2.29 K; v1 −2.32, −2.99). 보정이 총 전력을 맞추므로 LLC와 L2 사이 배분만 바뀌고, 그 배분은 peak에 거의 영향이 없다.

## 4. 상한 계산 2: GDVFS 여유 (에뮬레이션, `scripts/emu_combo.py`, `table_emu.md`)

**방법:** layout_bound `emu_layout.py`(GDVFS 74.5 °C 규칙, stock, r 0.15, HF base 기록, 낮은 core는 0.97 V / 2.25 GHz, 기록 시간은 다시 맞추지 않음)에 cb-drowsy 절감을 기록마다 넣었다: `llc<i>`, `core<i>_l2`의 (전력 − 동적) × 데이터 몫 × (1 − R) × s. s는 3절 보정값. 5 GDVFS 앱 × {team, team+D, L2L_10, L2L_10+D}. team과 L2L_10(s = 0)은 layout_bound 에뮬레이션과 같은 값이 나왔다(team 낮은 동작점 % 29.5 / 18.8 / 48.8 / 42.8 / 49.3 그대로, L2L_10은 첫 반복들이 같아 중간에 멈추고 layout_bound 값을 썼다).

성능 환산: owner gem5 L2L_10 GDVFS 쌍의 앱별 비 k = (gem5 이득 %) / (에뮬레이션 낮은 동작점 % 감소)로 바꿨다. 같은 앱에서 같은 비가 cb-drowsy에도 맞는다는 가정이다(cb-drowsy는 core가 아니라 캐시 전력을 줄이므로 열점까지 가는 길이 다르다). streamcluster는 k가 음수(−0.02)라 환산값은 의미가 없다.

| 앱 | s | 낮은 동작점 %: team / team+D / L2L_10 / L2L_10+D (n) | 감소 %p: D / L2L_10 / L2L_10+D | stretch_mean %: team / team+D / L2L_10 / L2L_10+D | k (%/%p) | 환산 이득 % (team 대비): D / L2L_10 / L2L_10+D | L2L_10+D vs team+D % |
| --- | ---: | --- | --- | --- | ---: | --- | ---: |
| swaptions | 0.57 | 49.3 / 43.5 / 39.5 / 33.0 (12) | 5.8 / 9.8 / 16.3 | 17.01 / 15.00 / 13.62 / 11.37 | 0.164 | +0.96 / +1.61 / +2.67 | +1.72 |
| blackscholes | 0.65 | 29.5 / 21.8 / 19.5 / 12.3 (9) | 7.7 / 10.0 / 17.2 | 10.35 / 7.65 / 6.84 / 4.32 | 0.142 | +1.09 / +1.42 / +2.44 | +1.34 |
| freqmine | 0.56 | 48.8 / 42.6 / 38.3 / 31.4 (15) | 6.3 / 10.5 / 17.4 | 16.09 / 14.03 / 12.63 / 10.36 | 0.204 | +1.28 / +2.15 / +3.56 | +2.27 |
| bodytrack | 0.57 | 18.8 / 14.0 / 9.9 / 5.8 (14) | 4.8 / 8.9 / 13.0 | 5.77 / 4.31 / 3.18 / 1.78 | 0.262 | +1.25 / +2.34 / +3.40 | +2.14 |
| streamcluster | 0.34 | 42.8 / 38.3 / 32.6 / 27.5 (12) | 4.5 / 10.2 / 15.2 | 3.92 / 3.51 / 2.99 / 2.52 | -0.022 | -0.10 / -0.22 / -0.33 | -0.23 |
| 평균 (4앱, streamcluster 제외) | | | | | | +1.15 / +1.88 / +3.02 | +1.87 |

- n = L2L_10+D 반복 수. 각 반복의 낮은 동작점 %는 마지막 반복들에서 0.1 %p 안으로 멈췄다(blackscholes 12.3 ×7, bodytrack 5.8 ×9, freqmine 31.4/31.5, streamcluster 27.5 ×5, swaptions 32.9/33.0). 15회를 다 채우지 않고 멈춘 뒤 마지막 두 반복의 평균을 썼다.
- **GDVFS 여유에서도 더해진다.** 낮은 동작점 시간 감소는 결합이 단독 합과 ±0.7 %p 안이다(합 / 결합 %p: swaptions 15.6 / 16.3, blackscholes 17.7 / 17.2, freqmine 16.8 / 17.4, bodytrack 13.7 / 13.0, streamcluster 14.7 / 15.2). cb-drowsy 위에서도 L2L_10의 감소 몫은 단독 때와 같다(L2L_10+D − D: 10.5, 9.5, 11.1, 8.2, 10.7 %p; 단독 9.8, 10.0, 10.5, 8.9, 10.2 %p).
- 환산 이득(4앱 평균, streamcluster 제외): cb-drowsy 단독 +1.15%, L2L_10 단독 +1.88%(gem5 실측 그대로), 결합 +3.02%(팀 floorplan·drowsy 없음 대비). cb-drowsy 위에서 L2L_10이 더하는 몫 +1.87%로 단독(+1.88%)과 같다.
- load +1 지연 상한(layout_bound l: swaptions 0.33, blackscholes 1.30, freqmine 1.35, bodytrack 1.15, streamcluster 0.91%)을 빼면 cb-drowsy 위 L2L_10 순이득은 swaptions +1.39, blackscholes +0.04, freqmine +0.92, bodytrack +0.99, streamcluster −1.14%, 4앱 평균 +0.84%, 5앱 평균 +0.44%다. L2L_10 단독 순이득(5앱 +0.45%)과 같다. 즉 cb-drowsy와 합쳐도 L2L_10 몫은 늘지도 줄지도 않는다.
- 이 환산은 에뮬레이션 낮은 동작점 시간 → gem5 이득의 비를 L2L_10 gem5 쌍에서 가져왔다. cb-drowsy가 GDVFS 아래서 실제로 얼마나 빨라지는지는 gem5로 잰 적이 없다. 에뮬레이션은 기록 시간을 다시 맞추지 않고, cb-drowsy의 깨움 에너지와 cycle 변화(팀 측정 −0.06 ~ +0.20%, dedup 제외)를 넣지 않았다.

**v2 정정 (2026-12-17, `table_emu_v2.md`):** 같은 정정을 넣어 team+D, L2L_10+D를 다시 돌렸다(`emu_v2/`, `logs_v2/`). 4앱 평균 환산 이득은 D +1.16, 결합 +3.01, cb-drowsy 위 L2L_10 몫 +1.86%로 v1과 0.01 %p 안이다. 낮은 동작점 %는 앱별로 0.1 %p 안에서 같다. streamcluster L2L_10+D v2는 시작이 늦어 반복 수가 적다(표의 n).

## 5. 추천 run

마감 2026-12-18 23:59. 지금 2026-12-16 21시. 약 50시간. PC1은 gem5 동시 5개, run당 6 ~ 9시간.

| 순위 | 후보 | 비교 | 앱·run 수 | 시간 | 기대 이득 | 실패할 수 있는 이유 |
| --- | --- | --- | --- | --- | --- | --- |
| **1 (추천)** | 팀 틀 replay: cb-drowsy + L2L_10 floorplan | 팀 cb-drowsy run(8앱)의 전력 기록을 L2L_10 floorplan으로 HotSpot replay (`rc_thermal.py 0.14` + `layout.install`) vs 같은 run의 팀 floorplan 값(팀 표). 팀 base run도 같은 방식으로 L2L_10 replay하면 4칸 표가 된다 | 8앱 × {base, cb-drowsy} = 16 replay, **gem5 0** | replay 앱당 수십 분, 병렬로 1 ~ 2시간. 팀 run 출력 받는 시간 별도 | 최고 온도: cb-drowsy 단독 −1.29 K → 결합 약 −2.0 K(팀 base 대비, stock r0.14 screening −2.05). L2L_10 몫 평균 −0.74 K(CPU 4앱 −0.75 ~ −1.88, canneal·dedup·fluidanimate +0.1 ~ +0.3). 성능 비용은 load +1 상한 −0.26 ~ +1.35%(layout_bound 7.3절 l, 다른 바이너리) | 팀 run 출력(power.txt.gz, waffle.json, LP 구간 파일)이 Promms PC에만 있다. 팀 회계(stock)와 하위 유닛 전력 분할(owner gen spec은 HF run의 앱별 고정 비율)이 맞는지 확인 필요. corr 회계로는 이득이 없다(+0.69 K) |
| 2 | gem5 GDVFS 결합 | team+D+GDVFS vs L2L_10+D+GDVFS (같은 새 바이너리) | 5앱 × 2 = 10 run (2 묶음) | merge·online GDVFS 수정·재빌드 3 ~ 5시간 + 시작 상태(에뮬레이션 마지막 상태, team+D는 `emu/<app>_team_s<s>/`, L2L_10+D는 다시 돌려 start.steady를 남겨야 함, 약 1시간) + 12 ~ 18시간 = 16 ~ 24시간 | L2L_10+D vs team+D 환산 +1.34 ~ +2.27%(4앱 평균 +1.87%, streamcluster −0.23%), load +1 상한을 빼면 4앱 +0.84%, 5앱 +0.44%. L2L_10 단독 gem5 결과(+1.46%, 순 +0.45%)와 같은 크기라 새로 보여 주는 것이 적다 | gem5 재빌드(SLICC) 실패나 지연, online GDVFS 수정의 검증 시간, owner 기존 GDVFS run(team, L2L_10)은 바이너리가 달라(o3 interrupt 패치 없음) cb-drowsy 자체의 GDVFS 이득은 이 10 run으로 잴 수 없다(그러려면 team+GDVFS 5 run 추가, 3 묶음 18 ~ 27시간, 마감 위험) |
| – | T2 directory P/C-state | – | – | – | – | 코드 없음 |

**가장 추천: 1번(팀 틀 HotSpot replay).** gem5 없이 팀 cb-drowsy run 위에서 결합 온도를 바로 낸다(screening 기대: 팀 base 대비 −2.05 K, cb-drowsy 단독 대비 −0.74 K, stock r0.14). 필요한 것은 팀 run 출력 파일 전달뿐이다. 2번은 마감 안에 들 수는 있지만 재빌드(SLICC 변경)와 online GDVFS 수정이 앞에 있고, 에뮬레이션으로 본 L2L_10 몫(+1.87%, 순 +0.44 ~ +0.84%)이 단독 결과와 같아 결합으로 새로 얻는 숫자가 적다. 2번을 한다면 1번이 끝난 뒤, 그리고 PC1이 비어 있을 때 한다.

- 3절과 4절의 요약: 온도(자기 정상 상태)와 GDVFS 여유 둘 다 cb-drowsy와 L2L_10은 거의 더해진다(겹침 ≤ 0.11 K, 낮은 동작점 시간 감소는 합과 ±0.7 %p 안). 결합은 각각보다 낫지만, cb-drowsy를 기준선으로 놓으면 L2L_10이 더하는 몫은 L2L_10 단독과 같은 크기(stock r0.14 −0.74 K, GDVFS 순 +0.44%)라 owner 판정 기준(−1.0 K 또는 순 +1%)에는 여전히 못 미친다.

## 6. 1번 run 준비: 팀 틀 HotSpot replay (2026-12-17)

8앱 × {base, cb-drowsy} × {team, L2L_10} = 16 칸 중 base 8앱 × 2 floorplan은 끝났다. cb-drowsy 8 run은 팀 run 출력이 오면 돌린다.

### 6.1 방법 (`scripts/replay_team.py`, `run_replay.sh`, `summ_replay.py`)
- 팀 브랜치 `problem2/rc_thermal.py`와 같은 순서다. thermal.config의 `-r_convec`을 0.14로 둔다. `p2_thermal.run`은 dumps 0..n−2(n = power.txt.gz의 기록 수, 끝 표시에서 잘린 마지막 기록은 뺌), 최대 20 pass, 0.02 K로 자기 정상 상태(`st/start.steady`)를 만든다. `p2_thermal.replay`는 그 상태에서 기록마다 HotSpot transient(`th/thermal.json`)를 돈다.
- 팀 코드: `origin/shadow-tag-drowsy-llc-l2` e65c139의 `git archive` 사본(PC1 `p2check/combine_team/teamcode_e65c139/`, 고치지 않음)을 import한다. 그래서 cb-drowsy run의 `waffle.json`(`llc_sleeping`, `l2_sleeping`, `llc_wakes`, `l2_wakes`, `ways_off`, `l2_ways_off`)이 팀과 같은 식으로 전력에 들어간다. energy model은 `rconv_sweep/hf/pw/energy`(HF `pw/energy`, `p2check/pw/energy`와 md5 같음)다.
- L2L_10: `--layout layout_bound/layouts/gen/L2L_10_<app>_stock.json`. `layout.install`이 chip.flp와 ptrace를 하위 유닛 조각으로 펴고, 블록 온도는 조각의 전력 몫 가중 평균으로 되돌린다(p2_fs.py `--layout`, emu_layout.py와 같다). replay는 HotSpot이 쓴 조각 온도(`step.ttrace`)를 따로 남긴다.
- 기록별 McPAT 입력: base는 `rconv_sweep/inputs/<app>_base`(이미 있음)를 쓰고, cb-drowsy는 첫 replay가 `combine_team/inputs/<app>_cb-drowsy`에 한 기록씩 만든다(`rconv_sweep/scripts/lazy.py`). 팀 브랜치의 `p2_mcpat.py`, `p2_energy.py`, `configs/`는 이 브랜치 기준(93309ba)과 같다.
- 지표(`summary.json`, °C):
  - `rp_mean`: 기록마다 모든 조각의 면적 가중 평균을 내고 그 시간 평균을 낸 값(팀 표 "평균 온도")
  - `rp_peak`: 기록별 가장 뜨거운 조각의 최댓값(팀 표 "최고 온도"; L2L_10에서는 하위 유닛 조각 기준)
  - `rp_peak_block`: 같은 값을 팀 블록으로 읽은 것(조각 가중 평균)
  - `st_peak`, `st_mean`: 자기 정상 상태
  - `power_w`: replay 평균 칩 전력

  L2L_10은 다이가 7.1% 넓어 차가운 면적이 늘므로, 면적 평균 온도에는 그 몫도 들어 있다.

### 6.2 검증 (`table_replay_base.md`)
- **base run이 팀 base run과 같다.** PC1의 HF LoopPoint base run 8개(`rconv_sweep/stage/<app>_base`, HF revision 49df514)의 측정 cycle은 팀 표(`results/P2_CB_DROWSY.md`)의 base cycle과 8앱 모두 같다(114,682,424 / 72,072,015 / 410,537,971 / 130,814,522 / 111,194,858 / 57,102,709 / 86,082,584 / 81,938,731).
- **team floorplan replay = 팀 표.** 8앱 base 모두 평균 온도, 최고 온도, 칩 전력이 팀 표와 0.00 차이다(전력 최대 0.005 W, 표의 반올림). 그래서 팀 표의 "평균 온도"는 replay 기록의 면적 평균의 시간 평균이고, "최고 온도"는 replay 기록 중 가장 뜨거운 블록의 최댓값이다.
- **L2L_10 replay와 layout_bound.** base L2L_10의 자기 정상 상태 peak Δ(team 대비)는 layout_bound screening(stock r0.14)과 5앱에서 0.02 K 안이다. freqmine, streamcluster, swaptions는 replay 쪽 이득이 0.20 ~ 0.24 K 작다(replay −1.50 / −1.60 / −1.76, screening −1.72 / −1.80 / −2.00). layout_bound 3절이 적은 screening과 전체 loop 차(stock 최대 0.21 K)와 같은 크기다. screening은 누설을 선형으로 근사하고, 이 세 앱은 열점이 exu 조각으로 옮겨 간다.
- **drowsy 경로(합성 확인, `make_synth.py`):** blackscholes base run에 `waffle.json`을 만들어 붙였다. 모든 기록, bank, L2에서 잠든 줄을 같게 두었다(llc_sleeping 16 × s, l2_sleeping 8 × s, s = 0.991, 깨움 0). team floorplan replay는 105.88 W, 평균 70.60, 최고 77.24 °C다. 팀이 측정한 blackscholes cb-drowsy는 105.856 W, 70.59, 77.23 °C로 0.02 안이다. 그래서 팀 코드의 drowsy 전력 식이 이 replay 안에서 돈다. 같은 합성 run의 L2L_10은 104.82 W, 69.67, 76.52 °C다. 4칸으로 놓으면 결합 −2.21 K, cb-drowsy 위 L2L_10 몫 −0.72 K(최고 온도)이고, screening v2(−2.25, −0.74)와 맞는다.

### 6.3 base 절반 결과 (팀 틀, r0.14, 최고 온도 = 하위 유닛 조각, °C)

| 앱 | base·team | base·L2L_10 | Δ (K) | 평균 온도 team / L2L_10 |
| --- | ---: | ---: | ---: | --- |
| blackscholes | 78.73 | 77.82 | −0.91 | 72.11 / 71.09 |
| bodytrack | 78.33 | 77.42 | −0.91 | 68.96 / 68.10 |
| canneal | 61.25 | 61.66 | +0.41 | 59.12 / 58.74 |
| dedup | 72.49 | 72.13 | −0.36 | 64.11 / 63.57 |
| fluidanimate | 73.28 | 73.45 | +0.17 | 65.75 / 65.13 |
| freqmine | 83.75 | 82.24 | −1.51 | 76.59 / 75.08 |
| streamcluster | 80.77 | 79.11 | −1.66 | 74.32 / 73.14 |
| swaptions | 84.15 | 82.39 | −1.76 | 76.32 / 74.78 |
| 평균 | 76.59 | 75.78 | −0.82 | 69.66 / 68.70 |

- 팀 블록으로 읽은 최고 온도는 canneal 61.38(+0.13), freqmine 81.62(−2.13), swaptions 82.14(−2.01)이고, 나머지는 조각 기준과 같다.
- 이것은 cb-drowsy가 없는 base 위의 L2L_10이다. cb-drowsy 위 몫은 screening v2로 평균 −0.72 K(자기 정상 상태), 합성 blackscholes로 −0.72 K(replay 최고 온도)다.

### 6.4 Promms 님에게 받을 파일
cb-drowsy run 8개(blackscholes, bodytrack, canneal, dedup, fluidanimate, freqmine, streamcluster, swaptions)다. base run은 받지 않는다(PC1의 HF run과 같은 run이다).
- 팀 PC의 위치: 팀 브랜치 `problem2/gem5/run_compare.sh`를 `LP=1`로 돌렸으므로 `$TOOL_ROOT/p2check/cmp_lp/<app>_cb-drowsy/`다(`C=$P/cmp_lp`, `out=$C/${app}_${pol}`, 52줄). 팀 표를 만든 rc_thermal 출력은 그 사람이 정한 ST_DIR, TH_DIR에 있다.

| 파일 (run 폴더 안) | 필수 | 크기 (base run 기준 추정) | 쓰는 곳 |
| --- | --- | --- | --- |
| `power.txt.gz` | 필수 | 10 ~ 79 MB(canneal), 8개 약 200 MB | 기록별 McPAT 입력, 기록 수 |
| `waffle.json` | 필수 | HF waffle run 0.4 ~ 6.8 MB. cb-drowsy는 키가 더 많아(`llc_sleeping`, `l2_sleeping`, `llc_wakes`, `l2_wakes`, `l2_ways_off`, `way_log`, `l2_log`) 그보다 클 것 | drowsy·L2 전력 |
| `config.json` | 거의 필수 | 약 3 MB | `p2_mcpat.convert`가 읽는다. 없으면 `run_replay.sh`가 `p2check/restore_check_lp_blackscholes/config.json`을 대신 넣는다(rconv_sweep이 HF run에 한 방식). drowsy run 설정이 McPAT 입력에 다르게 들어가는지는 확인하지 못했다 |
| `phases.json`, `trace.json` | 권장 | 수 KB | 측정 cycle 확인(팀 표 cycle과 대조) |
| 팀 rc_thermal 0.14 출력의 `TH_DIR/thermal.json`, `ST_DIR/start.steady` | 선택 | 수십 MB | team floorplan cb-drowsy replay를 기록 단위로 대조 |
| `stats.txt.gz` | 필요 없음 | 100 ~ 950 MB | – |

- **둘 곳(PC1 WSL):** `~/projects/swe3021-toolchain/p2check/combine_team/team_runs/<app>_cb-drowsy/`에 위 파일을 바로 넣는다(예: `team_runs/bodytrack_cb-drowsy/power.txt.gz`). 선택 파일은 `team_runs/<app>_cb-drowsy/team_rc014/{st,th}/`에 둔다.

### 6.5 파일이 오면 실행할 명령 (PC1)

```sh
# WSL 셸 안에서
cd /mnt/c/Users/user/orca/workspaces/swe3021-multicore-thermal/weakfish
ls ~/projects/swe3021-toolchain/p2check/combine_team/team_runs/*_cb-drowsy/{power.txt.gz,waffle.json}   # 8 x 2개
POLS=cb-drowsy NJ=4 bash research/core_hotspot/combine_team/scripts/run_replay.sh
# 표: ~/projects/swe3021-toolchain/p2check/combine_team/replay/table_replay.md (16칸 + 검증 표)
# 한 앱만: APPS=bodytrack POLS=cb-drowsy bash research/core_hotspot/combine_team/scripts/run_replay.sh
```

Windows 쪽에서는 `wsl.exe -d Ubuntu-24.04 -- env POLS=cb-drowsy NJ=4 bash /mnt/c/Users/user/orca/workspaces/swe3021-multicore-thermal/weakfish/research/core_hotspot/combine_team/scripts/run_replay.sh`로 돌린다.

- 예상 시간: base 절반(NJ 4, 에뮬레이션과 동시)은 1시간 50분 걸렸다. team floorplan은 2 ~ 12분, L2L_10은 11 ~ 27분이고, canneal L2L_10이 68분이다. cb-drowsy는 기록별 입력 만들기가 더해진다(앱당 5초 ~ 6분, canneal 메모리 약 6 GB). 그래서 1.5 ~ 2.5시간으로 본다.
- 끝난 칸(`summary.json`)은 건너뛰고, 반쯤 만든 폴더는 `replay/failed/`로 옮긴 뒤 다시 돈다.
- 확인할 것: 표 맨 위의 검증 표에서 cb-drowsy 줄이 팀 표(평균, 최고, 칩 전력)와 0.0x 안인지 본다. 다르면 config.json(대체본 여부)이나 받은 run이 팀 표를 만든 run과 같은지부터 본다.

### 6.6 실제 파일 없이 확인하지 못한 것
- cb-drowsy `waffle.json`의 실제 키와 길이. 팀 `p2_fs.py`는 `ways_off`, `l2_ways_off`, `llc_sleeping`, `l2_sleeping`, `llc_wakes`, `l2_wakes`를 기록마다 붙인다(`--drowsy-wake`, `--l2-ways`, `--l2-drowsy-wake`일 때; 675, 682 ~ 724, 766, 856 ~ 858줄). line gating 키(`llc_gate_off` 등)는 `--line-gate`를 쓰지 않은 cb-drowsy에는 없을 것이다. FG-DVFS를 쓰지 않으므로 `fg`도 없을 것이다. 합성 확인은 위 6개 키로만 했다.
- 기록 수와 키 배열 길이가 맞는지(p2_thermal은 dump 번호로 바로 index한다).
- cb-drowsy run의 `power.txt.gz`에 L1D way-halting 카운터가 더 들어 있는 경우(팀 커밋 e65c139 메시지: 결과는 그 카운터가 있던 바이너리로 돌림). p2_mcpat이 모르는 이름을 무시한다고 보지만 그 파일로 돌려 보지 않았다.
- `config.json`이 없을 때 대체본이 같은 McPAT 입력을 내는지.
- 팀 표의 cb-drowsy 값이 이 코드(e65c139 p2_thermal)와 같은 energy model로 계산됐는지. base는 0.00으로 맞았다.
- dedup cb-drowsy는 cycle이 base보다 5.98% 적다(팀 표). 측정 구간이 같은 일이라는 LoopPoint 전제와 다르지만, replay는 그 run의 기록을 그대로 쓴다.

## 파일
- `scripts/combo.py`: screening(보정 `calib`, 결합 `eval`), `scripts/run_combo.sh`
- `scripts/emu_combo.py`: GDVFS 에뮬레이션 + cb-drowsy 절감(`layout_bound/scripts/emu_layout.py`에서 만듦), `scripts/run_emu.sh`, `scripts/run_emu_d.sh`
- `scripts/summ_combo.py`, `scripts/summ_emu.py`: 표; `scripts/_peek.py`, `_traj.py`: 에뮬레이션 진행 확인
- `calib.json`(앱별 s), `combo.jsonl`(46 기준선 × 9 경우의 peak), `table_screen.md`, `table_emu.md`: v1. `calib_v2.json`, `combo_v2.jsonl`, `table_screen_v2.md`, `table_emu_v2.md`: v2(팀 way 몫 반영)
- 6절: `scripts/replay_team.py`(팀 rc_thermal + layout.install + 조각 온도), `scripts/run_replay.sh`(16칸 실행), `scripts/summ_replay.py`(표), `scripts/make_synth.py`(합성 drowsy 확인), `scripts/run_emu_v2.sh`, `table_replay_base.md`(base 절반과 검증 표)
- PC1 원본: `~/projects/swe3021-toolchain/p2check/combine_team/`(`emu/`, `logs/`, `emu_v2/`, `logs_v2/`, `replay/`, `replay_check/`(합성·검증 replay), `teamcode_e65c139/`, `inputs/`, `team_runs/`)
