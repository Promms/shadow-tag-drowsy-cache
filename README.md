# Shadow-tag Cost-Benefit Drowsy Cache

A leakage-saving scheme for the shared LLC and the private L2 of a 16-core chip, implemented in gem5 (Ruby) and evaluated against WaFFLe with a gem5 → McPAT → HotSpot flow.

In every cache set, only the `k` most recently used lines stay awake. The other lines keep their data and sleep at a low voltage (drowsy). `k` is chosen per LLC bank and per L2 every 2M cycles, from hit counts that a small shadow-tag array collects per LRU position, using a cost-benefit rule. No way is powered off and no DVFS is used.

This was the SWE3021 Multi-core Project (Fall 2026). The documents under `docs/` and `results/` are written in Korean.

## Results

Eight PARSEC apps (simlarge, 16 threads), relative to `base` (no power management). `waffle` is our reproduction of WaFFLe [WF] on the same platform, and `cb-drowsy` is the proposal.

| App | `waffle` cycles | `waffle` energy | `cb-drowsy` cycles | `cb-drowsy` energy | Peak temperature: `base` / `waffle` / `cb-drowsy` (°C) |
| --- | ---: | ---: | ---: | ---: | ---: |
| blackscholes | +0.00% | −3.61% | +0.02% | −6.03% | 78.73 / 77.86 / 77.23 |
| bodytrack | +0.25% | −3.88% | +0.19% | −5.11% | 78.33 / 77.52 / 77.26 |
| canneal | +39.99% | +16.49% | −0.06% | −7.61% | 61.25 / 59.33 / 60.27 |
| dedup | +0.45% | −2.08% | −5.98% | −9.37% | 72.49 / 72.70 / 72.24 |
| fluidanimate | −10.25% | −5.18% | +0.00% | −5.49% | 73.28 / 74.14 / 72.34 |
| freqmine | +0.11% | −0.33% | +0.00% | −7.60% | 83.75 / 83.62 / 81.44 |
| streamcluster | +7.98% | −3.27% | +0.20% | −3.46% | 80.77 / 77.85 / 79.73 |
| swaptions | +0.00% | −2.50% | +0.01% | −7.33% | 84.15 / 83.42 / 81.96 |
| **Mean** | **+3.99%** | **−0.74%** | **−0.72%** | **−6.52%** | **76.59 / 75.81 / 75.31** |

- The mean is the geometric mean of the per-app ratios for cycles and energy, and the arithmetic mean for temperature.
- `cb-drowsy` uses less energy than `waffle` on all eight apps (−5.8% on average) and stays within 0.2% of the `base` run time on seven of them.
- Run time of these multithreaded workloads is sensitive to when threads meet at synchronization points. The large swings (canneal and fluidanimate under `waffle`, dedup under `cb-drowsy`) come from that, not from the amount of work, which is the same in every run.
- Full tables with chip power and average temperature: [results/P2_CB_DROWSY.md](results/P2_CB_DROWSY.md) and [results/p2_cb_drowsy.csv](results/p2_cb_drowsy.csv).

## How it works

- **Why not turn ways off.** WaFFLe powers LLC ways off when the miss ratio is below a fixed threshold. A powered-off way loses its data, so every later access to that data becomes a miss. On this platform the fixed thresholds either turned off almost nothing or cost run time (streamcluster +8%).
- **Drowsy lines.** A sleeping line keeps its data at 0.48 V. Touching it costs one extra cycle and a small wake-up energy (values from CACTI-P), and nothing is refetched from memory.
- **Shadow tags.** One in eight sets is sampled (128 of 1,024 sets per LLC bank, 64 of 512 sets per L2). The sampled sets have a tag-only copy and one hit counter per LRU position. Because sleeping changes neither the data nor the LRU order, the counters give the number of wake-ups for every possible `k` at once, whatever `k` is in use.
- **Cost-benefit rule.** Each interval, the smallest `k` is chosen such that (1) for every sleeping position, the wake-up energy is lower than the leakage saved, and (2) the total wake-up delay stays under 1% of the interval. The 1% cap is the only hand-picked value. The other values are computed from CACTI-P and McPAT.
- **Evaluation model.** The one-cycle wake-up is simulated in gem5, the wake-up energy is added to the dynamic energy of the bank, and a sleeping line is assumed to keep 43% of its leakage (0.48 V ÷ 1.12 V).

The history of the design, including what was tried and dropped, is in [docs/PROGRESS.md](docs/PROGRESS.md).

## Platform

| Item | Value |
| --- | --- |
| Simulator | gem5 v25.1.0.1, x86 full system, Ruby `MESI_Three_Level`, Garnet 4×4 mesh (XY routing), 16 tiles |
| Core | O3, 3 GHz / 1.12 V, width 8, ROB 200 |
| Caches | L1 I/D 64 KB, private L2 256 KB 8-way, shared LLC of 16 banks × 1 MB 16-way, LRU |
| Memory | DDR3-1600, two channels |
| Power and temperature | McPAT 22 nm, HotSpot with a 145-block floorplan, ambient 47 °C, convection resistance 0.14 K/W |
| Workloads | PARSEC simlarge, 16 threads: blackscholes, bodytrack, canneal, dedup, fluidanimate, freqmine, streamcluster, swaptions |
| Measured region | LoopPoint windows: one warm-up interval, then five measured intervals. Window ends are loop-branch markers, so every run does the same work |
| Power record | Every 0.1M cycles. Each run starts from the steady-state temperature of its own average power |
| WaFFLe settings | Way decision every 2M cycles, POWER_DOWN 0.025, POWER_UP 0.04, way limit 8, low operating point 1.2 GHz / 0.76 V |

## Repository layout

| Path | Contents |
| --- | --- |
| `problem2/` | Policies (`drowsy_policy.py`, `waffle_policy.py`, `gdp_policy.py`), per-interval power and temperature (`p2_mcpat.py`, `p2_energy.py`, `p2_thermal.py`, `rc_thermal.py`), gem5 → McPAT → HotSpot converters (`gem5_to_mcpat.py`, `mcpat_to_hotspot.py`). Per-file notes: [problem2/README.md](problem2/README.md) |
| `problem2/gem5/` | gem5 configuration (core, two- and three-level cache meshes, run script), check scripts, comparison script `run_compare.sh` |
| `problem2/gem5/patches/` | 16 patches for gem5 v25.1.0.1. The last one, `p2-shadow-tag-drowsy`, is the proposal |
| `patches/` | McPAT and HotSpot patches |
| `scripts/` | Installation and environment check |
| `configs/` | Pinned tool versions, core parameters, power and thermal settings |
| `tests/` | Unit tests |
| `docs/` | Work record ([PROGRESS.md](docs/PROGRESS.md)), gem5 bugs found and fixed ([GEM5_KNOWN_ISSUES.md](docs/GEM5_KNOWN_ISSUES.md)), comparison of our WaFFLe implementation with the paper ([WAFFLE_PAPER_AUDIT.md](docs/WAFFLE_PAPER_AUDIT.md)), sources of the core parameters ([HASWELL_BASE.md](docs/HASWELL_BASE.md)) |
| `results/` | Final tables ([P2_CB_DROWSY.md](results/P2_CB_DROWSY.md), [P2_BASE_WS_WAFFLE.md](results/P2_BASE_WS_WAFFLE.md)) and the earlier GDP and WaFFLe reproduction experiments ([EXPERIMENTS.md](results/EXPERIMENTS.md)) |

## Data

Run outputs, checkpoints and disk images are not in this repository. The Hugging Face dataset [seunghaLee/shadow-tag-drowsy-cache-data](https://huggingface.co/datasets/seunghaLee/shadow-tag-drowsy-cache-data) holds:

- the LoopPoint checkpoints of the eight apps,
- the per-event energy model,
- the power records, temperature results and start states of the 32 final runs (eight apps × `base`, `ws`, `waffle`, `cb-drowsy`).

## Setup

Run on Linux or WSL Ubuntu. The tools are installed outside the repository in a tool folder (default `~/projects/swe3021-toolchain`, set `TOOL_ROOT` to change it).

```bash
sudo bash scripts/install_dependencies.sh   # Ubuntu packages needed for the builds
bash scripts/setup.sh                       # fetch and build gem5, McPAT, HotSpot at the versions in configs/tools.lock.json; Python environment
python3 scripts/fetch_parsec.py             # Linux kernel and PARSEC disk image (about 8.1 GB compressed)
source ~/projects/swe3021-toolchain/venv/bin/activate
python scripts/doctor.py                    # check the installation
```

### Experiment builds

`setup.sh` leaves a stock build. The experiment builds are made separately in the tool folder. `<repo>` is the path of this repository.

gem5 (v25.1.0.1 `c8222cc`, with `MESI_Two_Level` and `MESI_Three_Level` in one binary). The patches must be applied in this order:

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

McPAT and HotSpot (the HotSpot sources use CRLF line endings, hence `--ignore-whitespace`):

```bash
cd ~/projects/swe3021-toolchain
cp -a mcpat mcpat_p2 && (cd mcpat_p2 && git apply <repo>/patches/mcpat-l1d-ports.patch && make -j2 CXX=g++ CC=gcc)
cp -a hotspot hotspot_p2 && (cd hotspot_p2 && git apply --ignore-whitespace <repo>/patches/hotspot-final-state.patch && make)
```

## Running

Run the gem5 commands from `~/projects/swe3021-toolchain/gem5`.

```bash
# 1. Checkpoint at the start of the ROI (Linux boot on 16 atomic cores, PARSEC simlarge)
build/X86_P2/gem5.opt -d <outdir> <repo>/problem2/gem5/p2_fs.py three checkpoint \
    --workload bodytrack --size simlarge --checkpoint ~/projects/swe3021-toolchain/p2check/ckpt/three_bodytrack_simlarge

# 2. Comparison runs on the LoopPoint window, with a power record every 0.1M cycles
LP=1 bash <repo>/problem2/gem5/run_compare.sh bodytrack:base bodytrack:ws bodytrack:waffle
LP=1 bash <repo>/problem2/gem5/run_compare.sh bodytrack:cb-drowsy

# 3. Temperature, each run starting from its own steady state (convection resistance 0.14 K/W)
cd <repo> && PYTHONPATH=. python3 problem2/rc_thermal.py 0.14 <run dir> <energy model dir> <steady-state output dir> <temperature output dir>
```

Without `LP=1`, `run_compare.sh` runs a fixed window instead (50M warm-up cycles, then 20 intervals of 5M cycles), which the GDP experiments used.

Policy names accepted by `run_compare.sh`:

| Name | Meaning |
| --- | --- |
| `base` | No power management, LRU in the LLC. Reference for `ws`, `waffle`, `cb-drowsy` |
| `ws` | WaFFLe way shutdown only ([WF] Algorithm 1) |
| `fgdvfs` | WaFFLe fine-grained DVFS only ([WF] Algorithm 2) |
| `waffle` | Way shutdown and fine-grained DVFS |
| `cb-drowsy` | The proposal |
| `none` | No power management. Reference for the GDP policies |
| `p1`, `p2` | GDP bank shutdown policies (block migration, requests held while a bank turns off) |
| `gdvfs` | Core DVFS driven by a temperature threshold |
| `gdp1`, `gdp2` | GDVFS with P1 / P2 |

The temperature step needs three inputs under `p2check/` in the tool folder: the per-event energy model (`python -m problem2.p2_energy build`), the leakage-versus-temperature tables (`python -m problem2.p2_thermal leakage` and `leakage-low`), and the start temperature state of each workload.

Tests:

```bash
python -m unittest discover -s tests -v
```

## Notes for reading the code

Comments in the code cite the papers by tag and refer to "plan step N".

| Tag | Paper |
| --- | --- |
| [GDP] | S. Chakraborty, H. K. Kapoor, "Analysing the Role of Last Level Caches in Controlling Chip Temperature", IEEE TSUSC 3(4), 2018 |
| [TH] | S. Chakraborty, "Energy and Thermal Management of CMPs by Dynamic Cache Reconfiguration", PhD thesis, IIT Guwahati, 2018 |
| [WF] | S. Chakraborty, M. Själander, "WaFFLe: Gated Cache-Ways with Per-Core Fine-Grained DVFS for Reduced On-Chip Temperature and Leakage Consumption", ACM TACO 18(4), 2021 |

| Step | Contents |
| --- | --- |
| 1 | Platform and run procedure: 16-tile 4×4 mesh, checkpoint → warm-up → measurement |
| 2 | Per-interval power and temperature: 0.1M-cycle records, per-event energy model, 145-block floorplan, HotSpot transient |
| 3 | LLC bank shutdown and remap (requests for a bank that is off go to a target bank) |
| 4 | Block migration when a bank turns off, and return when it turns on |
| 5 | GDP policies P1 and P2 |
| 6 | GDVFS (per-core clock domains, temperature feedback during the run) |
| 7 | GDP1 and GDP2 combined, and the comparison runs |
| 8 | WaFFLe: LLC way shutdown ([WF] Algorithm 1) and DVFS of the requesting core during an LLC fetch ([WF] Algorithm 2) |

GDP settings: T = 5M cycles, δ = 5%, at most 10 (P1) / 12 (P2) banks off, GDVFS threshold 74.5 °C, low operating point 2.25 GHz / 0.97 V.
