# 작업 기록

이 저장소의 코드가 어떤 순서로, 어떤 근거로 지금 모양이 되었는지를 날짜순으로 적었다. 날짜는 모두 2026년이다.
결과 수치는 [results/](../results/)의 문서가 기준이고, gem5에서 찾은 문제는 [GEM5_KNOWN_ISSUES.md](GEM5_KNOWN_ISSUES.md)에 있다.

## 목적과 비교 구조

- 목적: LLC 쪽 절전 기법으로 16코어 칩의 에너지와 온도를 줄이는 제안을 만들고, 같은 조건에서 기존 기법과 비교한다.
- 비교 기준은 WaFFLe([WF])이다. 처음에는 GDP([GDP])가 기준이었고 11월 말에 WaFFLe으로 바꿨다. 논문 표기는 저장소 [README](../README.md)에 있다.
- 앱마다 네 실행을 한 표에 놓는다.

| 이름 | 내용 |
| --- | --- |
| `base` | 절전 기법 없음. LLC와 사설 L2의 교체 정책은 LRU. 다른 실행이 한 일을 재는 잣대다 |
| `ws` | WaFFLe의 LLC way 끄기만 ([WF] Algorithm 1) |
| `waffle` | way 끄기 + FG-DVFS(LLC가 메모리에서 가져오는 동안 요청 코어를 낮은 동작점으로, [WF] Algorithm 2). 비교 기준 |
| `cb-drowsy` | 제안. LLC 뱅크와 사설 L2의 세트마다 최근에 쓴 줄 k개만 깨워 두고, 나머지는 데이터를 지닌 채 낮은 전압으로 재운다. k는 표본 세트의 shadow tag가 센 위치별 hit로 2M cycle마다 정한다. way는 끄지 않고 FG-DVFS도 쓰지 않는다 |

- 워크로드: PARSEC simlarge 16스레드 여덟 앱(blackscholes, bodytrack, canneal, dedup, fluidanimate, freqmine, streamcluster, swaptions). x264는 게스트가 ROI 직후 죽어 뺐다.
- 측정 구간: LoopPoint로 고른 창. 워밍업 1구간 뒤 측정 5구간이고, 워밍업 끝과 측정 끝을 루프 분기 마커(PC:횟수)로 정해 모든 실행이 같은 일을 한다. 측정 중 0.1M cycle마다 전력 기록을 남긴다.
- 전력과 온도: McPAT 22 nm, Vdd 1.12 V, HotSpot, 주위 47 °C, 코어 7분할(열 블록 145개), 대류 열저항 0.14 K/W. 온도는 실행마다 자기 평균 전력의 정상 상태에서 시작한다.
- 플랫폼: gem5 v25.1.0.1, x86, Ruby `MESI_Three_Level`, 4×4 Garnet mesh 16타일, O3 코어 16개(3 GHz). 사설 L2 256 KB 8-way, LLC 1 MB 16-way 뱅크 16개, DDR3-1600.

## 1. GDP 구현 (11-22 ~ 11-27)

- **구성.** 3단계 캐시(사설 L1·L2, 공유 LLC)를 주 구성으로 했다. 현대 CPU의 LLC가 공유 L3이기 때문이다. gem5 v25.1에 Alpha가 없어 ISA는 x86이다. 캐시 지연은 O3 pointer chase로 맞췄다(L1 3, L2 11, LLC는 hop 0에서 31 cycle에 hop마다 +4).
- **기구와 정책을 나눴다.** 뱅크 끄기, remap, 블록 이동은 SLICC로 구현하고 정책은 Python에서 바꿔 끼운다. Ruby random tester 1,200만 load와 FS 실행으로 확인했다.
- **gem5 수정.** 이 과정에서 합쳐진 load의 stale 데이터, `MESI_Three_Level` flush 경로, MESI functional 읽기 문제를 찾아 고쳤다(GEM5_KNOWN_ISSUES 0.1~0.3).
- **측정 방식.** ROI checkpoint에서 실행마다 O3로 워밍업한 뒤 잰다. 캐시 내용을 담은 Ruby checkpoint는 복원 뒤 deadlock으로 멈춰 쓰지 않았다.
- **공정은 22 nm.** 32 nm / 1.12 V([WF]의 공정)에서는 누설과 온도를 번갈아 계산하는 반복이 발산했다(열 폭주).
- **McPAT L1D 포트를 고쳤다.** L1D 면적 5.32 → 1.64 mm², 코어 누설(340 K) 2.045 → 1.481 W.
- **확인: 꺼진 뱅크는 열 완충이 되지 못한다.** bodytrack에서 뱅크 16개를 모두 꺼도 코어 최고 온도는 65.64 °C에서 1.25 °C 내려가는 데 그쳤다(가운데 4개만 끄면 0.36 °C).
- **결과.** "뱅크 끄기를 더하면 GDVFS만 쓸 때보다 온도가 더 내려간다"는 GDP의 주장은 재현되지 않았다. 뱅크 끄기를 더한 실행의 코어 온도는 GDVFS만 쓴 실행과 0.01 °C 안에서 같다. LLC는 칩 전력의 약 9%다.

## 2. WaFFLe 재현과 기준 전환 (11-28 ~ 12-02)

- **구현.** way 끄기는 세트 안 이동 포함, 기준 0.025 / 0.04, 결정 간격 2M cycle, way 한도 8(논문에 없는 값). FG-DVFS의 낮은 동작점은 1.2 GHz / 0.76 V다.
- **교체 정책은 LRU.** 논문 Table 1대로다. Ruby 기본값(TreePLRU)이 그대로 들어가 있던 것을 way 끄기 시험에서 찾았다.
- **miss 수는 "LLC가 메모리에서 가져온 횟수"로 센다.** Ruby의 demand miss 통계는 다른 코어가 가진 블록으로 넘긴 요청도 세기 때문이다(bodytrack에서 76,111건 중 메모리 요청은 263건). 논문과의 대조는 [WAFFLE_PAPER_AUDIT.md](WAFFLE_PAPER_AUDIT.md)에 있다.
- **첫 판정.** WaFFLe의 성능 손해는 GDP보다 작지만 최고 온도도 GDP보다 덜 내린다(fluidanimate 최고 온도 −0.11 °C, `base` 73.32 °C).
- **기준을 WaFFLe으로 바꾸고** 여덟 앱의 기준선을 돌리기로 했다.
- **제안의 출발점.** 고정 기준 대신 손익으로 판단하려고 LLC hit가 세트 안 어느 위치에서 나는지를 쟀다. fluidanimate는 way 하나를 꺼도 잃는 hit가 평균 19회로 손익 경계(약 40회) 아래였다.
- **고정 cycle 창의 문제.** 정책마다 같은 cycle 동안 한 일의 양이 달라, 명령어 수 차이가 규칙의 효과가 아니라 스레드 배치 차이로 나왔다. 그래서 창의 끝도 LoopPoint 마커로 같은 지점에 맞추기로 했다(12-02 팀 결정).

## 3. LoopPoint 창과 기준선 재실행 (12-03 ~ 12-05)

- **시작 온도.** 각 실행은 자기 평균 전력의 정상 상태에서 시작한다. 그 전에는 모든 정책이 한 실행의 정상 상태를 같이 썼다.
- **`hlt` 문제.** streamcluster `waffle`이 `base`보다 cycle이 98.3% 많았고, 16코어가 모두 잠든 기록이 38.5%였다. 원인은 gem5 x86 `hlt`가 걸려 있는 인터럽트를 보지 않고 코어를 재우는 것이었다(GEM5_KNOWN_ISSUES 0.4). 고친 뒤 +8.42%가 되었고, 여덟 앱의 `base`·`waffle`을 모두 다시 돌렸다.
- **남은 +8.42%는 way 끄기에서 온다.** way가 뱅크당 6개쯤 꺼지면 작업 데이터가 LLC에 다 들어가지 않는다. 늘어난 명령어는 barrier spin(87%)과 커널 코드(13%)이고, 계산의 양은 같다.
- **열 폭주.** freqmine `base`의 정상 상태가 대류 열저항 0.15 K/W에서 발산했다. McPAT의 22 nm 누설 표가 350 K부터 10 K마다 약 2배로 늘기 때문이다. 12-08에 모든 앱이 수렴하는 0.14 K/W로 정했다(방열 조건은 자유롭게 정해도 된다는 안내를 받았다).
- **두 PC의 빌드가 같은 결과를 낸다.** 같은 실행의 통계 9,347,683줄 중 다른 줄이 0이었다.

## 4. 제안의 변천 (12-05 ~ 12-10)

| 단계 | 시도 | 결과와 결정 |
| --- | --- | --- |
| 1 | way 끄기를 고정 기준 대신 손익 규칙으로(shadow tag의 위치별 hit로 손해를 재고, 성능 손해 1% 안에서 끈다) | way를 끄지 않는 앱에서는 전력 기록이 `waffle`과 비트 단위로 같다. shadow tag 자체는 결과를 바꾸지 않는다 |
| 2 | 같은 규칙을 사설 L2에도(8 way 중 최대 4) | fluidanimate 에너지 −0.85%, bodytrack −0.15%. 이득이 작다 |
| 3 | 재우기(drowsy)를 더함. 깨우기 지연은 CACTI-P 값(0.258 ns → 3 GHz에서 1 cycle), 재운 줄의 누설 비율은 0.48 V ÷ 1.12 V. k는 비용식으로 구간마다 정한다 | `waffle` 대비 에너지 bodytrack −1.97%, fluidanimate −6.43% |
| 4 | way를 LRU 순서로 비우기, 잠든 줄을 센 way 끄기 이득, 회복 miss 비용 | 이득이 없거나(±0.1%) 오히려 손해라 접었다 |
| 5 | **way 끄기를 그만둔다(12-07)** | 뱅크·구간당 손익분기가 way 끄기는 "잃는 hit 약 45회", 재우기는 "깨우기 약 4,886회"다. 재우기는 데이터를 남겨 회복 miss가 없다 |
| 6 | L1D way halting을 더함 | 효과를 보이려고 덧붙인 것이라 판단해 뺐다(12-09). 캐시 쪽 기본 문제를 먼저 풀기로 했다 |
| 7 | 빈 줄의 전원 끄기 | 이득이 checkpoint 복원 뒤 한 번도 쓰이지 않은 줄에서만 나왔다. 빈 캐시로 시작하는 시뮬레이션의 상태이고 실제 칩에는 없어서 버렸다 |
| 8 | **최종 모델(12-09)**: 세트마다 최근 k줄만 깨어 있고 빈 줄을 포함한 나머지는 잔다. 데이터에 닿는 모든 접근(hit, write-back, forward, 교체)이 줄을 깨운다. miss와 upgrade는 요청 시점에 깨우기 시작해 응답이 늦지 않는다 | `cb-drowsy`. 여덟 앱 실행 |
| 9 | 최종 모델 + FG-DVFS | 쓰지 않기로 했다(12-13). 아래 5절 |

- k 규칙의 값(k, 한도, 기준)은 손으로 고르지 않았다. 하드웨어 값(CACTI-P, McPAT)에서 계산하고, 사람이 정한 값은 성능 손해 상한 1% 하나다.
- 12-10에 dedup `cb-drowsy`가 멈췄다. gem5 x86 O3가 15 cycle 안에 받은 인터럽트 둘을 게스트 진입 하나로 처리하는 문제였다(GEM5_KNOWN_ISSUES 0.5). 고친 뒤 dedup만 다시 돌렸다. 다른 실행이 이 문제를 만나지 않았다는 것은 코어별 타이머 수로 확인했다.

## 5. WaFFLe 클럭 수정과 최종 결과 (12-11 ~ 12-13)

- **클럭 정렬 문제.** FG-DVFS로 코어 클럭을 낮췄다 올리면 코어의 클럭 edge가 Ruby 클럭 격자에서 벗어난 채 남아 L1D 접근이 적게 세어졌다(GEM5_KNOWN_ISSUES 0.6). 고친 뒤 여덟 앱의 `waffle`을 다시 돌렸고, 결과 표의 `waffle`은 이 재실행이다.
- **FG-DVFS를 제안에 넣지 않은 이유.** 이 칩은 코어별 L2와 16 MB LLC가 요청을 대부분 받아 내어 메모리를 기다리는 시간이 짧다. way 끄기에 FG-DVFS를 더해도 얻는 것이 작았고, canneal과 fluidanimate에서는 클럭 변화가 스레드 동기화 시점을 바꿔 실행 시간이 크게 흔들렸다(canneal +40.0%, fluidanimate −10.3%).
- **최종 제안은 `cb-drowsy` 하나다(12-13).** 여덟 앱의 `base` 대비 기하평균([P2_CB_DROWSY.md](../results/P2_CB_DROWSY.md)):

| | cycle | 전력 | 에너지 | 평균 최고 온도 |
| --- | --- | --- | --- | --- |
| `base` | | | | 76.59 °C |
| `waffle` | +3.99% | −4.56% | −0.74% | 75.81 °C |
| `cb-drowsy` | −0.72% | −5.84% | −6.52% | 75.31 °C |

- `waffle`과 직접 비교하면 cycle −4.5%, 전력 −1.3%, 에너지 −5.8%이고, 여덟 앱 모두 에너지가 `waffle`보다 낮다.
- 쓰지 않는 기구(halting, 빈 줄 전원 끄기, way 회복 규칙 등)의 코드를 뺀 gem5로 bodytrack `cb-drowsy`를 다시 돌려 통계 1,809,608줄 중 다른 줄이 0임을 확인한 뒤 이 저장소의 코드로 삼았다.

## 6. 팀원 floorplan과의 결합 시험 (12-16 ~ 12-17)

- **대상.** 팀원이 만든 floorplan: 실행 유닛을 McPAT 하위 유닛으로 나누고, 사설 L2의 절반을 띠로 만들어 뜨거운 두 블록 행 사이에 넣는다(다이 면적 +7.1%). 이 배치는 load 경로가 길어져 최악에는 load가 1 cycle 늦다.
- **방법.** 끝난 실행의 전력 기록에 floorplan만 바꿔 온도를 다시 계산했다. load +1 cycle의 비용은 `cb-drowsy`에 load 지연 1 cycle을 더한 실행을 여덟 앱에 돌려 쟀다.
- **결과.** 배치만 바꾼 최고 온도 차이는 `base` 여덟 앱 평균 −1.68 °C다. load +1 cycle의 실행 시간 비용은 여섯 앱에서 +0.12 ~ +1.35%였고, canneal(+30.59%)과 fluidanimate(−4.85%)는 5절과 같은 스레드 동기화 변동으로 범위 밖이었다.
- **결정.** 면적과 load 지연의 비용에 비해 온도 이득이 작아 최종 제안에는 넣지 않았다. 이 시험의 코드는 이 저장소에 없다.

## 원본 데이터

- Hugging Face 공개 데이터셋 [seunghaLee/shadow-tag-drowsy-cache-data](https://huggingface.co/datasets/seunghaLee/shadow-tag-drowsy-cache-data)에 LoopPoint checkpoint, 에너지 모델, 최종 실행 32개(여덟 앱 × `base`, `ws`, `waffle`, `cb-drowsy`)의 0.1M cycle 전력 기록·온도 결과·시작 상태가 있다.
- gem5 전체 통계(실행 32개에 9 GB)와 중간 실험의 원본은 남기지 않았다.
