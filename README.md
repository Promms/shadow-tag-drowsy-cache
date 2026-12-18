# Shadow-tag Cost-Benefit Drowsy LLC+L2 (gem5 + McPAT + HotSpot)

SWE3021 Multi-core Project의 코드다.

gem5 → McPAT → HotSpot으로 성능·전력·온도를 함께 보는 평가 흐름 위에서, 캐시를 이용한 에너지·온도 관리 기법을 구현하고 비교한 코드다.

- 16타일 4×4 mesh CMP에서 GDP(LLC 뱅크 끄기 P1·P2 + GDVFS)와 WaFFLe(LLC way 끄기 + 미스 단위 DVFS)를 gem5 Ruby에 구현했다.
- 제안 `cb-drowsy`(Shadow-tag Cost-Benefit Drowsy LLC+L2)를 같은 플랫폼·워크로드·실행 구간에서 WaFFLe과 비교했다. LLC와 사설 L2의 세트마다 최근에 쓴 줄 k개만 깨워 두고 나머지는 데이터를 지닌 채 재우며, k는 shadow tag가 센 위치별 hit와 비용 규칙으로 구간마다 정한다.

실행 원본, 체크포인트, 디스크 이미지는 포함하지 않는다. LoopPoint 체크포인트와 에너지 모델, 최종 실행 32개의 전력 기록과 온도 결과는 Hugging Face 데이터셋 [seunghaLee/shadow-tag-drowsy-cache-data](https://huggingface.co/datasets/seunghaLee/shadow-tag-drowsy-cache-data)에 있다.

## 폴더

| 경로 | 내용 |
| --- | --- |
| `problem2/` | 정책(`gdp_policy.py`, `waffle_policy.py`, `drowsy_policy.py`), 구간별 전력·온도 계산(`p2_mcpat.py`, `p2_energy.py`, `p2_thermal.py`), gem5 → McPAT → HotSpot 변환기(`gem5_to_mcpat.py`, `mcpat_to_hotspot.py`). 파일별 설명은 [problem2/README.md](problem2/README.md) |
| `problem2/gem5/` | gem5 설정(코어, 2·3단계 캐시 mesh, 실행 스크립트), 검증 스크립트, 비교 실행 스크립트 |
| `problem2/gem5/patches/` | gem5 v25.1.0.1에 적용하는 패치 16개 (마지막 `p2-shadow-tag-drowsy`가 제안) |
| `patches/` | McPAT·HotSpot 패치 |
| `scripts/` | 설치, 진단 |
| `configs/` | 도구 버전 고정, 코어 구성, 전력·열 조건 |
| `tests/` | 단위 테스트 |
| `docs/` | 날짜순 작업 기록([PROGRESS.md](docs/PROGRESS.md)), gem5에서 찾은 문제와 수정([GEM5_KNOWN_ISSUES.md](docs/GEM5_KNOWN_ISSUES.md)), WaFFLe 논문과 구현의 대조(`WAFFLE_PAPER_AUDIT.md`), 코어 파라미터 근거(`HASWELL_BASE.md`, 지금은 없는 초기 설정 파일 `configs/power_thermal.json`을 말하는 곳이 있다) |
| `results/` | 11월의 GDP·WaFFLe 재현 실험의 목적·설정·결과·해석 정리([EXPERIMENTS.md](results/EXPERIMENTS.md)), 여덟 앱의 base·ws·waffle 결과([P2_BASE_WS_WAFFLE.md](results/P2_BASE_WS_WAFFLE.md)), 제안 `cb-drowsy`를 더한 결과([P2_CB_DROWSY.md](results/P2_CB_DROWSY.md)) |

## 참고 논문

코드 주석의 표기는 아래 논문을 가리킨다.

| 표기 | 논문 |
| --- | --- |
| [GDP] | S. Chakraborty, H. K. Kapoor, "Analysing the Role of Last Level Caches in Controlling Chip Temperature", IEEE TSUSC 3(4), 2018 |
| [TH] | S. Chakraborty, "Energy and Thermal Management of CMPs by Dynamic Cache Reconfiguration", PhD thesis, IIT Guwahati, 2018 |
| [WF] | S. Chakraborty, M. Själander, "WaFFLe: Gated Cache-Ways with Per-Core Fine-Grained DVFS for Reduced On-Chip Temperature and Leakage Consumption", ACM TACO 18(4), 2021 |

## 설치

WSL Ubuntu(또는 Linux)에서 실행한다. 도구는 저장소 밖의 도구 폴더(기본값 `~/projects/swe3021-toolchain`, 바꾸려면 `TOOL_ROOT`)에 설치한다.

```bash
sudo bash scripts/install_dependencies.sh   # 빌드에 필요한 Ubuntu 패키지
bash scripts/setup.sh                       # configs/tools.lock.json의 gem5·McPAT·HotSpot 받기, 빌드, Python 환경
python3 scripts/fetch_parsec.py             # Linux 커널과 PARSEC 디스크 이미지 (압축 파일 약 8.1 GB)
source ~/projects/swe3021-toolchain/venv/bin/activate
python scripts/doctor.py                    # 설치 확인
```

### 실험용 도구 빌드

`setup.sh`가 만든 기본 빌드는 그대로 두고, 도구 폴더에서 실험용 빌드를 따로 만든다. `<repo>`는 이 저장소 경로다.

gem5 (v25.1.0.1 `c8222cc`, `MESI_Two_Level`과 `MESI_Three_Level`을 한 바이너리에):

```bash
cd ~/projects/swe3021-toolchain/gem5
for p in ruby-stale-coalesced-load ruby-three-level-flush ruby-mesi-functional-read ruby-bank-power \
         ruby-block-migrate ruby-power-stats p2-clock-domain ruby-delayhead-fifo ruby-bank-hold \
         ruby-way-gating p2-fg-dvfs p2-waffle-checks x86-hlt-pending-interrupt \
         o3-interrupt-taken-twice p2-fg-dvfs-align p2-shadow-tag-drowsy; do
  git apply <repo>/problem2/gem5/patches/$p.patch
done
scons defconfig build/X86_P2 build_opts/X86
scons setconfig build/X86_P2 USE_MULTIPLE_PROTOCOLS=y RUBY_PROTOCOL_MESI_Two_Level=y RUBY_PROTOCOL_MESI_Three_Level=y
scons build/X86_P2/gem5.opt -j4 --linker=lld
```

패치는 이 순서로 적용해야 한다.

McPAT과 HotSpot:

```bash
cd ~/projects/swe3021-toolchain
cp -a mcpat mcpat_p2 && (cd mcpat_p2 && git apply <repo>/patches/mcpat-l1d-ports.patch && make -j2 CXX=g++ CC=gcc)
cp -a hotspot hotspot_p2 && (cd hotspot_p2 && git apply --ignore-whitespace <repo>/patches/hotspot-final-state.patch && make)
```

HotSpot 소스는 CRLF라서 `--ignore-whitespace`가 필요하다.

## 실행

gem5 명령은 `~/projects/swe3021-toolchain/gem5`에서 실행한다.

```bash
# 1. ROI 시작에서 체크포인트 (Atomic 코어 16개로 Linux 부팅, PARSEC simlarge)
build/X86_P2/gem5.opt -d <출력> <repo>/problem2/gem5/p2_fs.py three checkpoint \
    --workload bodytrack --size simlarge --checkpoint ~/projects/swe3021-toolchain/p2check/ckpt/three_bodytrack_simlarge

# 2. 비교 실행: 체크포인트 복원, O3 워밍업 5천만 cycle, 5M cycle × 20 구간, 0.1M cycle마다 전력 기록,
#    끝나면 정책 재계산 검증과 온도 계산
bash <repo>/problem2/gem5/run_compare.sh bodytrack:none bodytrack:gdp1 bodytrack:gdp2
bash <repo>/problem2/gem5/run_compare.sh bodytrack:base bodytrack:ws bodytrack:fgdvfs bodytrack:waffle
```

`run_compare.sh`의 정책 이름:

| 이름 | 내용 |
| --- | --- |
| `none` | 기법 없음 (GDP 쪽 기준) |
| `p1`, `p2` | GDP 뱅크 정책 (블록 이동, 끄는 동안 요청 멈춤) |
| `gdvfs` | 온도 임계 기반 코어 DVFS |
| `gdp1`, `gdp2` | GDVFS + P1 / P2 |
| `base` | 기법 없음, LLC LRU (WaFFLe 쪽 기준) |
| `ws`, `fgdvfs`, `waffle` | WaFFLe way 끄기만, 미스 단위 DVFS만, 둘 다 |
| `cb-drowsy` | 제안. LLC와 사설 L2의 줄 재우기, k는 shadow tag와 비용 규칙으로 정함 |

온도 계산에는 도구 폴더 `p2check/` 아래의 이벤트 에너지 모델, 온도별 누설 표, 워크로드별 시작 온도 상태가 필요하다. 각각 `python -m problem2.p2_energy build`, `python -m problem2.p2_thermal leakage` / `leakage-low`, 기준 실행의 정상 상태 계산으로 만든다.

여덟 앱의 `base`·`ws`·`waffle` 결과([results/P2_BASE_WS_WAFFLE.md](results/P2_BASE_WS_WAFFLE.md))는 LoopPoint 구간 실행과, 실행마다 자기 정상 상태에서 시작하는 온도 계산(대류 열저항 0.14 K/W)으로 냈다:

```bash
LP=1 bash <repo>/problem2/gem5/run_compare.sh bodytrack:base bodytrack:ws bodytrack:waffle
LP=1 bash <repo>/problem2/gem5/run_compare.sh bodytrack:cb-drowsy    # 제안
cd <repo> && PYTHONPATH=. python3 problem2/rc_thermal.py 0.14 <실행 폴더> <이벤트 에너지 모델 폴더> <정상 상태 출력 폴더> <온도 출력 폴더>
```

테스트:

```bash
python -m unittest discover -s tests -v
```

## 구현 단계

코드 주석의 "plan step N"은 아래 단계를 가리킨다.

| 단계 | 내용 |
| --- | --- |
| 1 | 플랫폼과 실행 방식: 16타일 4×4 mesh, 체크포인트 → 워밍업 → 측정 |
| 2 | 구간별 전력·온도: 0.1M cycle 기록, 이벤트당 에너지 모델, 145블록 floorplan, HotSpot transient |
| 3 | LLC 뱅크 끄기와 remap (꺼진 뱅크의 요청을 타겟 뱅크로 넘김) |
| 4 | 뱅크를 끌 때 블록 이동, 켤 때 복귀 |
| 5 | GDP P1·P2 정책 |
| 6 | GDVFS (코어별 클럭 도메인, 실행 중 온도 되먹임) |
| 7 | GDP1·GDP2 통합과 비교 실행 |
| 8 | WaFFLe: LLC way 끄기([WF] Algorithm 1), LLC fetch 동안 요청 코어 DVFS([WF] Algorithm 2) |

주요 구성 ("plan section 2·3"):

| 항목 | 값 |
| --- | --- |
| 코어 | x86 O3, 3 GHz / 1.12 V, 폭 8, ROB 200, 16개 |
| 캐시 | L1 I/D 64 KB, 사설 L2 256 KB, 공유 LLC 1 MB 16-way × 16 뱅크 (`MESI_Three_Level`) |
| NoC | Garnet 4×4 mesh, XY 라우팅 |
| 메모리 | DDR3-1600 2채널 (gem5 `DualChannelDDR3_1600`, 지연이 고정이 아님) |
| 공정 | McPAT 22 nm |
| GDP | T = 5M cycle, δ = 5%, 최대 꺼짐 뱅크 10(P1) / 12(P2), GDVFS 임계 74.5 °C, 낮은 동작점 2.25 GHz / 0.97 V |
| WaFFLe | way 결정 간격 2M cycle, POWER_DOWN 0.025, POWER_UP 0.04, WayLimit 8, 낮은 동작점 1.2 GHz / 0.76 V |
