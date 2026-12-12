"""Problem 2 run method (plan step 1).

checkpoint: 16 Atomic cores boot Linux and start PARSEC. At ROI begin
(WORKBEGIN) the run saves a checkpoint and stops. With Ruby, stdlib runs
Atomic cores in atomic_noncaching mode, so the caches start empty.
restore: the same board with 16 P2 O3 cores restores the checkpoint, runs
--warmup ticks, resets stats, runs --measure ticks or to ROI end, and dumps.
lpprofile: LoopPoint analysis ([LP] Sabu et al., HPCA 2022) from an ROI
checkpoint with Atomic cores: the ROI is cut into regions of --region global
user instructions, each ending at a loop (backward) branch, and every region's
global BBV, per-core instructions and marker (branch PC, global execution
count) go to <outdir>/lp_profile.jsonl. Only user-mode code below 0x7f00..
(the program, not the kernel or shared libraries such as libpthread's spin
loops) counts. lp_select.py picks the representative window.
lpsave: replays the same analysis from the same checkpoint to the start of the
window lp_select.py chose (--lp-select), checks the marker, saves --save.
restore with --warmup-marker/--end-marker ([LP]'s region bounds): the warm-up
ends and the measurement ends when a loop branch PC has run N times (gem5
PcCountTracker, all cores together, counted from the restore), so every policy
does the same work; lp_marks.py gives the markers. --warmup and --measure are
then not used; the last power record ends at the end marker (shorter).

Run: build/X86_P2/gem5.opt -d <outdir> p2_fs.py two|three checkpoint|restore
     --workload blackscholes --checkpoint <dir> [--warmup N --measure N --interval CYCLES]
"""
import argparse
import json
import os
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import m5
import gem5.components.memory as gem5_memory
from gem5.components.boards.x86_board import X86Board
from gem5.components.processors.cpu_types import CPUTypes
from gem5.components.processors.simple_processor import SimpleProcessor
from gem5.isas import ISA
from gem5.resources.resource import DiskImageResource, KernelResource
from gem5.simulate.exit_event import ExitEvent
from gem5.simulate.simulator import Simulator

from p2_core import SPEC, configure_core

CORES = 16
CYCLE_TICKS = round(1e12 / 3e9)  # 3 GHz core clock in 1 ps ticks
parser = argparse.ArgumentParser()
parser.add_argument('levels', choices=['two', 'three'])
parser.add_argument('mode', choices=['checkpoint', 'restore', 'forward', 'warm', 'lpprofile', 'lpsave'],
                    help='forward: Atomic from --checkpoint until all cores are busy, save --save. '
                         'warm: O3 from --checkpoint for --warmup ticks, save --save')
parser.add_argument('--workload', required=True)
parser.add_argument('--size', default='simsmall', help='PARSEC input set, e.g. simsmall or simlarge')
parser.add_argument('--checkpoint', type=Path, required=True)
parser.add_argument('--warmup', type=int, default=0, help='ticks before the stats reset')
parser.add_argument('--measure', type=int, default=0, help='ticks to measure, 0 = to ROI end')
parser.add_argument('--interval', type=int, default=0,
                    help='cycles per stats dump (T = 5000000), 0 = one dump at the end')
parser.add_argument('--bank-test', action='store_true',
                    help='after each interval, turn a random LLC bank off or on (step 3 check)')
parser.add_argument('--way-test', action='store_true',
                    help='after each interval, shut down or turn on one LLC way in random banks (step 8-2 check)')
parser.add_argument('--lru', action='store_true',
                    help='three-level: private L2 and LLC replace by LRU ([WF] Table 1, WaFFLe runs); '
                         'without it they use the Ruby default TreePLRU, as every GDP run did')
parser.add_argument('--ways', action='store_true',
                    help='step 8: WaFFLe way shutdown ([WF] Algorithm 1) every 2M cycles; needs --trace')
parser.add_argument('--way-miss', choices=['fetch', 'demand'], default='fetch',
                    help='--ways: the miss count of the miss ratio. fetch (default, plan section 5): fetches '
                         'from memory the bank started (primary misses only). demand: the LLC demand misses '
                         '(Ruby m_demand_misses: primary + secondary, i.e. also requests that join a fetch in '
                         'flight), the literal #misses(B) of [WF] Algorithm 1 line 5')
parser.add_argument('--way-policy', choices=['waffle', 'cb', 'cb2'], default='waffle',
                    help='--ways rule: waffle = [WF] Algorithm 1 (miss ratio thresholds), cb = cost-benefit '
                         '(problem2/waffle_cb_policy.py; needs --shadow-sets), cb2 = its v2 (decide_v2)')
parser.add_argument('--shadow-sets', type=int, default=0,
                    help='LLC shadow tags: sampled sets per bank (0 = none); with --ways their counts '
                         'per interval go to waffle.json')
parser.add_argument('--l2-ways', action='store_true',
                    help='way gating of the private L2s by the cb2 rule with the L2 numbers '
                         '(problem2/l2_gate_policy.py); needs --ways, --lru and --l2-shadow-sets')
parser.add_argument('--l2-shadow-sets', type=int, default=0,
                    help='private L2 shadow tags: sampled sets per L2 (0 = none)')
parser.add_argument('--l2-way-test', action='store_true',
                    help='after each interval, shut down or turn on one way in random private L2s (check)')
parser.add_argument('--drowsy-wake', type=int, default=-1, metavar='W',
                    help='drowsy LLC lines on top of the way gating: in every set the k most recently used '
                         'valid blocks stay awake, the other valid blocks sleep with their data; k per bank '
                         'and interval by problem2/drowsy_policy.py; a data response from a sleeping block '
                         'leaves W LLC cycles later (-1 = no drowsy state); needs --ways, --lru and --shadow-sets')
parser.add_argument('--l2-drowsy-wake', type=int, default=-1, metavar='W',
                    help='drowsy private-L2 lines on top of --l2-ways, as --drowsy-wake for the LLC: k per L2 '
                         'and interval, W board cycles (-1 = no drowsy state)')
parser.add_argument('--drowsy-all', action='store_true',
                    help='drowsy lines, full model (RubyCache drowsy_all, patches/drowsy_all), for the LLC with '
                         '--drowsy-wake and the private L2s with --l2-drowsy-wake: in every set the k most '
                         'recently used blocks are awake and every other line sleeps, with or without a block; '
                         'every access to the data cells of a sleeping line wakes it (hits, written-back '
                         'data, forwards, replaced blocks); the line of a miss or an upgrade powers up when '
                         'the request starts and stays awake until its response. llc_sleeping / l2_sleeping '
                         'then count every sleeping line and llc_wakes / l2_wakes every wake; llc_drowsy_bad / '
                         'l2_drowsy_bad per record are the lines whose state differs from the rules (must be '
                         '0), llc_drowsy_filling / l2_drowsy_filling the lines of requests under way; needs '
                         '--no-way-close and no line gating')
parser.add_argument('--line-gate', type=int, default=-1, metavar='W',
                    help='power gating of the empty LLC lines: the data cells of a line that holds no block are '
                         'off; a line powers up when a block is allocated to it (at the miss) and is ready W '
                         'cycles later, and the response that carries the block waits for it (RubyCache '
                         'line_gate, patches/line_gate; -1 = none); llc_gate_* per record go to waffle.json; '
                         'needs --ways, --no-way-close and a warm-up')
parser.add_argument('--l2-line-gate', type=int, default=-1, metavar='W',
                    help='the same for the private L2s (l2_gate_* in waffle.json); needs --l2-ways, '
                         '--no-way-close and a warm-up')
parser.add_argument('--no-way-close', action='store_true',
                    help='experiment: the way rules run and log their commands (LLC, and the private L2s with '
                         '--l2-ways), but no way is closed or opened, so the capacity stays fixed; logged commands '
                         'show as refused. Lets --drowsy-wake / --l2-drowsy-wake run alone; needs --ways')
parser.add_argument('--fg-dvfs', action='store_true',
                    help='step 8: WaFFLe fine-grained DVFS ([WF] Algorithm 2): a core runs at the low '
                         'point while the LLC fetches a block for it; needs restore mode and --trace')
parser.add_argument('--migrate', action='store_true',
                    help='bank power changes move blocks (step 4) instead of writing back')
parser.add_argument('--hold-requests', action='store_true',
                    help='while a bank turns off, hold every L1 request to it until it is off '
                         '(GDP 4.1.1); without it only requests for a block in transit wait')
parser.add_argument('--policy', choices=['p1', 'p2'],
                    help='after each interval, run the GDP P1 or P2 policy (step 5)')
parser.add_argument('--trace', type=int, default=0,
                    help='cycles per power record (step 2, 100000); needs --interval, a multiple of it')
parser.add_argument('--trace-check', action='store_true',
                    help='with --trace, also write the full stats dump at every record '
                         '(all counters; use gem5 --stats-file=stats.txt.gz to keep it small)')
parser.add_argument('--gdvfs', type=float, metavar='CELSIUS',
                    help='step 6: after each power record, a core above this temperature runs '
                         'at the low V/F point until it is at or below it again; needs --trace')
parser.add_argument('--thermal-start', type=Path,
                    help='--gdvfs: start temperatures (start.steady of a baseline thermal run)')
parser.add_argument('--energy', type=Path,
                    help='--gdvfs: energy model dir (default <toolchain>/p2check/pw/energy)')
parser.add_argument('--save', type=Path, help='checkpoint to write (forward, warm)')
parser.add_argument('--chunk', type=int, default=10_000_000, help='forward: cycles per check')
parser.add_argument('--max-cycles', type=int, default=3_000_000_000, help='forward: give up after')
parser.add_argument('--busy-fraction', type=float, default=0.5,
                    help='forward: a chunk is parallel if every core ran this share of the busiest')
parser.add_argument('--busy-chunks', type=int, default=3, help='forward: parallel chunks in a row')
parser.add_argument('--region', type=int, default=200_000_000,
                    help='lpprofile/lpsave: global user instructions per LoopPoint region')
parser.add_argument('--max-regions', type=int, default=0,
                    help='lpprofile: stop after this many regions, 0 = to ROI end')
parser.add_argument('--lp-select', type=Path, help='lpsave: select.json from lp_select.py')
parser.add_argument('--warmup-marker', metavar='PC:N',
                    help='restore: warm-up ends when loop branch PC (hex) has run N times since the restore')
parser.add_argument('--end-marker', metavar='PC:N',
                    help='restore: the measurement ends when loop branch PC (hex) has run N times since the restore')
parser.add_argument('--toolchain', type=Path, default=Path.home() / 'projects/swe3021-toolchain')
args = parser.parse_args()

# With --hold-requests a request can wait for a whole bank shutdown (about 100
# cycles per block moved, up to 16,384 blocks), longer than Ruby's deadlock
# watchdog (500,000 cycles). The watchdog is raised to one T for those runs.
watchdog = 5_000_000 if args.hold_requests else None
if args.levels == 'two':
    from mesi_two_level_mesh import MESITwoLevelMesh
    hierarchy = MESITwoLevelMesh(l1i_size='64KiB', l1i_assoc=4, l1d_size='64KiB',
                                 l1d_assoc=4, l2_size='1MiB', l2_assoc=16,
                                 deadlock_threshold=watchdog)
else:
    from mesi_three_level_mesh import MESIThreeLevelMesh
    hierarchy = MESIThreeLevelMesh(l1i_size='64KiB', l1i_assoc=4, l1d_size='64KiB',
                                   l1d_assoc=4, l2_size='256KiB', l2_assoc=8,
                                   l3_size='1MiB', l3_assoc=16,
                                   deadlock_threshold=watchdog, lru=args.lru,
                                   shadow_sets=args.shadow_sets,
                                   l2_gate=args.l2_ways or args.l2_way_test,
                                   l2_shadow_sets=args.l2_shadow_sets,
                                   # drowsy lines: every line awake until the policy's first k
                                   drowsy_awake=16 if args.drowsy_wake >= 0 else -1,
                                   drowsy_wake=max(args.drowsy_wake, 0),
                                   l2_drowsy_awake=8 if args.l2_drowsy_wake >= 0 else -1,
                                   l2_drowsy_wake=max(args.l2_drowsy_wake, 0),
                                   line_gate=args.line_gate, l2_line_gate=args.l2_line_gate,
                                   drowsy_all=args.drowsy_all)

if args.mode in ('checkpoint', 'forward', 'lpprofile', 'lpsave'):
    processor = SimpleProcessor(cpu_type=CPUTypes.ATOMIC, isa=ISA.X86, num_cores=CORES)
else:
    processor = SimpleProcessor(cpu_type=CPUTypes.O3, isa=ISA.X86, num_cores=CORES)
    for core in processor.get_cores():
        configure_core(core.get_simobject())

board = X86Board(
    clk_freq='3GHz', processor=processor,
    memory=getattr(gem5_memory, SPEC['memory']['gem5_class'])(size=SPEC['memory']['size']),
    cache_hierarchy=hierarchy)
assert not args.shadow_sets or args.levels == 'three', 'shadow tags: three-level LLC only'
assert args.way_policy == 'waffle' or args.shadow_sets, '--way-policy cb needs --shadow-sets'
assert not (args.l2_ways or args.l2_way_test) or (args.levels == 'three' and args.lru), \
    'L2 way gating: three-level hierarchy with --lru'
assert not args.l2_ways or (args.ways and args.l2_shadow_sets), '--l2-ways needs --ways and --l2-shadow-sets'
assert args.drowsy_wake < 0 or (args.ways and args.lru and args.shadow_sets), \
    '--drowsy-wake needs --ways, --lru and --shadow-sets'
assert args.l2_drowsy_wake < 0 or args.l2_ways, '--l2-drowsy-wake needs --l2-ways'
assert args.line_gate < 0 or args.ways, '--line-gate needs --ways'
assert args.l2_line_gate < 0 or args.l2_ways, '--l2-line-gate needs --l2-ways'
assert (args.line_gate < 0 and args.l2_line_gate < 0) or (
    args.no_way_close and not args.policy and (args.warmup or args.warmup_marker)), \
    'line gating needs --no-way-close (a closed way is not handled), no bank policy and a warm-up ' \
    '(the first line count is taken at its end)'
assert not args.drowsy_all or (
    (args.drowsy_wake >= 0 or args.l2_drowsy_wake >= 0) and args.no_way_close and not args.policy
    and args.line_gate < 0 and args.l2_line_gate < 0), \
    '--drowsy-all needs --drowsy-wake or --l2-drowsy-wake, --no-way-close (a closed way is not handled), ' \
    'no bank policy and no line gating'
assert not args.no_way_close or args.ways, '--no-way-close needs --ways'
assert args.drowsy_wake != 0 and args.l2_drowsy_wake != 0, 'drowsy lines: W of at least 1 cycle (the rule divides by W)'
if args.gdvfs is not None:
    # Step 6 (C1): one clock/voltage domain per core with the two GDVFS points.
    # Only the core changes clock; its Ruby L1/L2 stay on the Ruby clock. The
    # local APIC timer is put on the board clock in mesi_three_level_mesh.py.
    from m5.objects import P2ClockDomain, VoltageDomain
    from problem2.p2_thermal import POINTS
    assert args.mode == 'restore' and args.trace and args.thermal_start, \
        '--gdvfs needs restore mode, --trace and --thermal-start'
    domains = []
    for i, core in enumerate(processor.get_cores()):
        cpu = core.get_simobject()
        cpu.clk_domain = P2ClockDomain(
            clock=[f'{mhz}MHz' for mhz, _ in POINTS], domain_id=i,
            voltage_domain=VoltageDomain(voltage=[f'{v}V' for _, v in POINTS]))
        domains.append(cpu.clk_domain)

if args.fg_dvfs:
    # Step 8 (W5, W6): one clock domain per core with the two WaFFLe points, and
    # the controller that lowers a core while an LLC bank fetches a block for it.
    from m5.objects import FgDvfsController, P2ClockDomain, VoltageDomain
    from problem2.p2_thermal import FG_POINT, POINTS
    assert args.mode == 'restore' and args.trace and args.gdvfs is None, \
        '--fg-dvfs needs restore mode and --trace, and not --gdvfs'
    cpus = [core.get_simobject() for core in processor.get_cores()]
    for i, cpu in enumerate(cpus):
        cpu.clk_domain = P2ClockDomain(
            clock=[f'{mhz}MHz' for mhz, _ in (POINTS[0], FG_POINT)], domain_id=i,
            voltage_domain=VoltageDomain(voltage=[f'{v}V' for _, v in (POINTS[0], FG_POINT)]))
    board.fg_dvfs = FgDvfsController(domains=[cpu.clk_domain for cpu in cpus], cpus=cpus)

LP_USER_END = 0x7f0000000000   # x86-64 Linux maps shared libraries and the stack above this
if args.mode in ('lpprofile', 'lpsave'):
    from m5.objects import AddrRange, LooppointAnalysis, LooppointAnalysisManager
    board.lp_manager = LooppointAnalysisManager(region_length=args.region)
    lp_cpus = [core.get_simobject() for core in processor.get_cores()]
    for cpu in lp_cpus:
        cpu.lp_probe = LooppointAnalysis(
            looppoint_analysis_manager=board.lp_manager,
            bb_valid_addr_range=AddrRange(start=0, end=LP_USER_END),
            marker_valid_addr_range=AddrRange(start=0, end=LP_USER_END))

marker_pairs, marker_hits = {}, []
if args.warmup_marker or args.end_marker:
    from m5.objects import PcCountTrackerManager
    from m5.params import PcCountPair
    assert args.mode == 'restore', '--warmup-marker/--end-marker need restore mode'
    for name, value in (('warmup', args.warmup_marker), ('end', args.end_marker)):
        if value:
            pc, n = value.split(':')
            marker_pairs[name] = PcCountPair(int(pc, 16), int(n))
    board.pc_manager = PcCountTrackerManager(targets=list(marker_pairs.values()))
    for core in processor.get_cores():
        core.add_pc_tracker_probe(list(marker_pairs.values()), board.pc_manager)

root = args.toolchain
board.set_kernel_disk_workload(
    kernel=KernelResource(local_path=str(root / 'resources/vmlinux-4.19.83')),
    disk_image=DiskImageResource(local_path=str(root / 'resources/parsec.img'),
                                 root_partition='1'),
    checkpoint=None if args.mode == 'checkpoint' else args.checkpoint,
    kernel_args=board.get_default_kernel_args() + [
        'rw', 'init=/bin/bash', '--', '-c',
        '"echo __PARSEC_INIT_BEGIN__; /bin/mount -t proc proc /proc; '
        '/bin/mount -t sysfs sysfs /sys; /sbin/m5 readfile | /bin/bash; /sbin/m5 exit"'],
    readfile_contents=f'''#!/bin/bash
export PATH=/sbin:/bin:/usr/sbin:/usr/bin:/usr/local/bin
cd /home/gem5/parsec-benchmark || {{ m5 exit; exit 1; }}
source env.sh
export OMP_NUM_THREADS={CORES}
mkdir -p /tmp/parsec-run
parsecmgmt -a run -p {args.workload} -c gcc-hooks -i {args.size} -n {CORES} -d /tmp/parsec-run > /tmp/parsec-run.log 2>&1
echo "__PARSEC_RUN_EXIT__:$?" >> /tmp/parsec-run.log
m5 writefile /tmp/parsec-run.log benchmark.log
m5 exit
''')

started = time.monotonic()
output = Path(m5.options.outdir)
events = []


def record(name, cause=None):
    events.append({'event': name, 'elapsed_seconds': round(time.monotonic() - started, 1),
                   'sim_tick': int(m5.curTick()), **({'cause': cause} if cause else {})})
    (output / 'phases.json').write_text(json.dumps(events, indent=2) + '\n')
    print('P2_PHASE ' + json.dumps(events[-1]), flush=True)


def save_at_roi():
    record('roi_begin')
    simulator.save_checkpoint(args.checkpoint)
    record('checkpoint_saved')
    return True


def end_roi():
    record('roi_end')
    return True


def hit_marker():
    """A PcCountTracker target was reached: note which one and stop run()."""
    cur = board.pc_manager.getCurrentPcCountPair()
    name = next((n for n, p in marker_pairs.items() if cur == p), 'unknown')
    marker_hits.append(name)
    record(f'marker_{name}', str(cur))
    return True


def bank_test_command(rng):
    """Turn a random bank on (if one is off) or off to a random target."""
    bpc = hierarchy.ruby_system.bank_power
    bpc.setMigrate(args.migrate)
    if args.hold_requests:
        bpc.setHoldRequests(True)
    states = [bpc.bankState(b) for b in range(CORES)]
    off = [b for b in range(CORES) if states[b] == 2]
    if off and rng.random() < 0.5:
        b = rng.choice(off)
        return f'on {b} {bpc.turnOn(b)}'
    targets = {bpc.targetOf(b) for b in range(CORES) if states[b] != 0}
    victims = [b for b in range(CORES) if states[b] == 0 and b not in targets]
    if not victims:
        return 'none'
    v = rng.choice(victims)
    t = rng.choice([b for b in range(CORES) if states[b] == 0 and b != v])
    return f'off {v}->{t} {bpc.turnOff(v, t)} states {states}'


def way_test_command(rng):
    """In half of the banks: one way back on, or one more way off (up to 8).
    Reports the gated ways, ways still being emptied and blocks left in gated ways."""
    bpc = hierarchy.ruby_system.bank_power
    done = []
    for b in sorted(rng.sample(range(CORES), CORES // 2)):
        off = bpc.waysOff(b)
        if off and rng.random() < 0.3:
            done.append(f'{b}+{int(bpc.wayOn(b))}')
        elif off < 8:
            done.append(f'{b}-{int(bpc.wayOff(b))}')
    return (' '.join(done) + f' gated {[bpc.waysOff(b) for b in range(CORES)]}'
            f' closing {[bpc.wayClosing(b) for b in range(CORES)]}'
            f' left {[bpc.gatedBlocks(b) for b in range(CORES)]}')


def l2_way_test_command(rng):
    """In half of the private L2s: one way back on, or one more way off (up to
    4, as l2_gate_policy.py). Reports as way_test_command."""
    gate = hierarchy.ruby_system.l2_gate
    done = []
    for c in sorted(rng.sample(range(CORES), CORES // 2)):
        off = gate.waysOff(c)
        if off and rng.random() < 0.3:
            done.append(f'{c}+{int(gate.wayOn(c))}')
        elif off < 4:
            done.append(f'{c}-{int(gate.wayOff(c))}')
    return (' '.join(done) + f' gated {[gate.waysOff(c) for c in range(CORES)]}'
            f' closing {[gate.wayClosing(c) for c in range(CORES)]}'
            f' left {[gate.gatedBlocks(c) for c in range(CORES)]}')


BANK = re.compile(r'ruby_system\.(?:l3|l2)_controllers(\d+)\.L2cache\.m_demand_accesses\s+(\d+)')
INSTS = re.compile(r'cores\d+\.core\.commitStats0\.numInsts\s+(\d+)')
SIMTICKS = re.compile(r'^simTicks\s+(\d+)', re.M)


def last_dump():
    """Per-bank LLC accesses and system IPC of the last stats dump (as c1.py)."""
    text = (output / 'stats.txt').read_text()
    text = text[text.rindex('Begin Simulation Statistics'):]
    banks = {int(b): int(n) for b, n in BANK.findall(text)}
    insts = sum(int(n) for n in INSTS.findall(text))
    cycles = int(SIMTICKS.search(text).group(1)) / CYCLE_TICKS
    return [banks[b] for b in range(CORES)], insts / cycles


def trace_window(records):
    """Per-bank LLC accesses and system IPC over power records (one interval T).
    IPC = all committed instructions / elapsed cycles of the nominal clock. A
    core's numCycles is not used: gem5 adds the cycles a core slept only when it
    wakes, so no core's count has to equal the elapsed time (found 2026-11-26)."""
    total = lambda key: sum(r.get(key, 0) for r in records)
    ruby = 'board.cache_hierarchy.ruby_system.'
    accesses = [int(total(f'{ruby}l3_controllers{b}.L2cache.m_demand_accesses')) for b in range(CORES)]
    insts = sum(total(f'board.processor.cores{c}.core.commitStats0.numInsts') for c in range(CORES))
    return accesses, insts / (len(records) * args.trace)


def policy_command(policy, log, window=None):
    """Feed the last interval to the policy and carry out its action.
    Our decision: while a bank is still OFFING or ONING the policy is not
    called for that interval, so every action starts from stable banks."""
    bpc = hierarchy.ruby_system.bank_power
    bpc.setMigrate(args.migrate)
    if args.hold_requests:
        bpc.setHoldRequests(True)
    accesses, ipc = window or last_dump()
    states = [bpc.bankState(b) for b in range(CORES)]
    entry = {'interval': len(log), 'accesses': accesses, 'ipc': ipc, 'states': states}
    if any(s in (1, 3) for s in states):
        entry['busy'] = True
    else:
        action = policy.step(accesses, ipc)
        if action:
            ok = (bpc.turnOff(action.bank, action.target) if action.kind == 'off'
                  else bpc.turnOn(action.bank))
            if not ok:
                raise RuntimeError(f'controller refused {action} with states {states}')
            entry['action'] = [action.kind, action.bank, action.target]
    log.append(entry)
    (output / 'policy.json').write_text(json.dumps(log, indent=1) + '\n')
    return entry


def core_insts():
    """Committed instructions per core in the last stats dump."""
    text = (output / 'stats.txt').read_text()
    text = text[text.rindex('Begin Simulation Statistics'):]
    per = dict((int(c), int(n)) for c, n in
               re.findall(r'cores(\d+)\.core\.commitStats0\.numInsts\s+(\d+)', text))
    return [per.get(c, 0) for c in range(CORES)]


if args.mode == 'checkpoint':
    simulator = Simulator(board=board, on_exit_event={ExitEvent.WORKBEGIN: save_at_roi})
    record('boot_begin')
    simulator.run()
elif args.mode == 'forward':
    # Measurement window, plan step 1 option A: skip the serial start of the
    # ROI with Atomic cores. A chunk is parallel when every core committed at
    # least --busy-fraction of the busiest core's instructions; after
    # --busy-chunks parallel chunks in a row the checkpoint is saved.
    assert args.save, '--save is required'
    simulator = Simulator(board=board, on_exit_event={ExitEvent.WORKEND: end_roi})
    record('restored')
    simulator.set_max_ticks(args.chunk * CYCLE_TICKS)
    done, streak = 0, 0
    while done < args.max_cycles:
        simulator.run()
        m5.stats.dump()
        m5.stats.reset()
        done += args.chunk
        if events[-1]['event'] == 'roi_end':
            raise RuntimeError('ROI ended before a parallel phase')
        insts = core_insts()
        parallel = max(insts) > 0 and min(insts) >= args.busy_fraction * max(insts)
        streak = streak + 1 if parallel else 0
        print('P2_FORWARD ' + json.dumps({'cycles': done, 'parallel': parallel, 'insts': insts}),
              flush=True)
        if streak >= args.busy_chunks:
            break
    assert streak >= args.busy_chunks, 'no parallel phase within --max-cycles'
    simulator.save_checkpoint(args.save)
    record('checkpoint_saved')
elif args.mode in ('lpprofile', 'lpsave'):
    def lp_region_record(k):
        """Region k just ended: its record. Counters are cleared after this (also in lpsave,
        so both runs count the same way)."""
        mgr = board.lp_manager
        lens = mgr.getBBInstMap()
        bbv = {f'{pc:x}': n * lens.get(pc, 1) for pc, n in mgr.getGlobalBBV().items()}
        core = [sum(n * lens.get(pc, 1) for pc, n in cpu.lp_probe.getLocalBBV().items()) for cpu in lp_cpus]
        pc = mgr.getMostRecentBackwardBranchPC()
        rec = {'region': k, 'tick': int(m5.curTick()), 'elapsed_s': round(time.monotonic() - started, 1),
               'insts': int(mgr.getGlobalInstCounter()), 'core_insts': core,
               # all instructions (kernel and libraries too) per core since the restore
               'core_total_cum': [int(cpu.totalInsts()) for cpu in lp_cpus],
               'marker': [f'{pc:x}', int(mgr.getMostRecentBackwardBranchCount()) if pc else 0], 'bbv': bbv}
        mgr.clearGlobalBBV()
        mgr.clearGlobalInstCounter()
        for cpu in lp_cpus:
            cpu.lp_probe.clearLocalBBV()
        return rec

    if args.mode == 'lpprofile':
        fh = open(output / 'lp_profile.jsonl', 'w')

        def lp_profile_region():
            k = 0
            while True:
                rec = lp_region_record(k)
                fh.write(json.dumps(rec) + '\n')
                fh.flush()
                print('P2_LP ' + json.dumps({x: rec[x] for x in ('region', 'tick', 'elapsed_s', 'insts', 'marker')}),
                      flush=True)
                k += 1
                yield bool(args.max_regions) and k >= args.max_regions

        def lp_profile_end():
            record('roi_end')
            rec = lp_region_record(-1)       # the partial last region, -1 = ROI end
            fh.write(json.dumps(rec) + '\n')
            fh.flush()
            yield True

        simulator = Simulator(board=board, on_exit_event={
            ExitEvent.SIMPOINT_BEGIN: lp_profile_region(), ExitEvent.WORKEND: lp_profile_end()})
        record('restored')
        simulator.run()
        fh.close()
        record('lpprofile_end', simulator.get_last_exit_event_cause())
    else:
        assert args.save and args.lp_select, '--save and --lp-select are required'
        sel = json.loads(args.lp_select.read_text())
        start, expect = sel['start_region'], sel['start_marker']
        assert start >= 1, 'start_region 0 is the ROI checkpoint itself; copy it instead'

        def lp_save_region():
            k = 0
            while True:
                rec = lp_region_record(k)
                k += 1
                if k == start:         # region start-1 ended: the window starts here
                    got = {'marker': rec['marker'], 'tick': rec['tick']}
                    print('P2_LPSAVE ' + json.dumps({'expected': expect, 'got': got}), flush=True)
                    assert got['marker'] == expect['marker'], \
                        f'marker differs from the profile: {got} vs {expect} (run not deterministic?)'
                    simulator.save_checkpoint(args.save)
                    record('checkpoint_saved')
                    (args.save / 'lp_window.json').write_text(json.dumps(
                        {**{x: sel[x] for x in sel if x not in ('labels', 'timeline')}, 'saved_at': got},
                        indent=2) + '\n')
                    yield True
                yield False

        def lp_save_end():
            record('roi_end')
            raise RuntimeError('ROI ended before the window start')
            yield True

        simulator = Simulator(board=board, on_exit_event={
            ExitEvent.SIMPOINT_BEGIN: lp_save_region(), ExitEvent.WORKEND: lp_save_end()})
        record('restored')
        simulator.run()
        assert events[-1]['event'] == 'checkpoint_saved', 'no checkpoint saved'
elif args.mode == 'warm':
    # Option B: warm the caches with O3 cores, then save (Ruby saves cache contents).
    assert args.save and args.warmup, '--save and --warmup are required'
    simulator = Simulator(board=board, on_exit_event={ExitEvent.WORKEND: end_roi})
    record('restored')
    simulator.run(max_ticks=args.warmup)
    m5.stats.dump()
    record('warmup_end', simulator.get_last_exit_event_cause())
    assert events[-2]['event'] != 'roi_end', 'ROI ended during warm-up'
    print('P2_WARM ' + json.dumps({'insts': core_insts()}), flush=True)
    simulator.save_checkpoint(args.save)
    record('checkpoint_saved')
else:
    simulator = Simulator(board=board, on_exit_event={ExitEvent.WORKEND: end_roi,
                                                      ExitEvent.SIMPOINT_BEGIN: hit_marker})
    record('restored')
    if args.warmup_marker:
        simulator.run(max_ticks=m5.MaxTick)
        assert marker_hits == ['warmup'], f'warm-up marker not reached first: {marker_hits}'
        record('warmup_end')
    elif args.warmup:
        simulator.run(max_ticks=args.warmup)
        record('warmup_end')
    if args.end_marker:
        args.measure = 0          # runs to the end marker (or ROI end)
    m5.stats.reset()
    if args.trace:
        # Step 2: one power record per --trace cycles (dump + reset to the
        # PowerTrace visitor only). The policy sums the records of each T.
        # stats.txt gets no per-T dumps in this mode (with --trace-check it
        # gets one dump per record).
        from power_trace import PowerTrace
        assert args.interval and args.interval % args.trace == 0, '--interval must be a multiple of --trace'

        def make_trace():
            # The Ruby objects exist only after the first run() builds the system.
            ruby = hierarchy.ruby_system
            caches = ([c.Icache for c in ruby.l1_controllers] + [c.Dcache for c in ruby.l1_controllers] +
                      [c.cache for c in ruby.l2_controllers] + [c.L2cache for c in ruby.l3_controllers])
            return PowerTrace(output / 'power.txt.gz', [c.get_simobject() for c in processor.get_cores()],
                              caches, board.memory.mem_ctrl, ruby.network.routers)
        trace = None
        steps = args.interval // args.trace
        (output / 'trace.json').write_text(json.dumps({'trace_cycles': args.trace,
                                                       'interval_cycles': args.interval}) + '\n')
        simulator.set_max_ticks(args.trace * CYCLE_TICKS)
        left = -(-args.measure // (args.interval * CYCLE_TICKS)) if args.measure else -1
        if args.policy:
            from gdp_policy import Mesh, P1Policy, P2Policy
            policy = (P1Policy if args.policy == 'p1' else P2Policy)(Mesh(4, 4))
            policy_log = []
        # LLC bank states at the start of each record (banks.json, read by
        # p2_thermal). Bank commands come only between records, so a bank that
        # starts a record OFF (2) is off for all of it.
        bank_start = [0] * CORES
        bank_log = []

        def bank_states_now():
            bpc = hierarchy.ruby_system.bank_power
            return [bpc.bankState(b) for b in range(CORES)]
        if args.gdvfs is not None:
            from problem2.p2_energy import PARTS
            from problem2.p2_thermal import Stepper, record_inputs
            thermal = output / 'thermal'
            energy = args.energy or args.toolchain / 'p2check/pw/energy'
            stepper, seen = None, set()
            levels = [0] * CORES          # perf level of each core in the coming record
            gdvfs_log = {'threshold_c': args.gdvfs, 'points': POINTS, 'levels': [], 'core_temp_c': []}

            def gdvfs_step():
                """Step 6 (C2): power and temperature of the record just dumped,
                then each core's V/F point for the next record."""
                global stepper, levels
                k = len(gdvfs_log['levels'])
                record = {name: float(v) for name, v in trace.records[-1].items()}
                seen.update(record)
                stats, routers, seconds = record_inputs(output, thermal / 'inputs' / f'dump{k}', record, seen)
                stepper = stepper or Stepper(thermal, energy, args.thermal_start, seconds)
                bank_on = [s != 2 for s in bank_start]
                temps = stepper.step(stats, routers, bank_on, levels)
                # A core's temperature is that of its hottest part.
                core_c = [max(temps[f'core{i}_{u}'] for u in PARTS) - 273.15 for i in range(CORES)]
                gdvfs_log['levels'].append(levels)
                gdvfs_log['core_temp_c'].append(core_c)
                levels = [int(t > args.gdvfs) for t in core_c]
                for domain, level in zip(domains, levels):
                    domain.getCCObject().setPerfLevel(level)
                (output / 'gdvfs.json').write_text(json.dumps(gdvfs_log) + '\n')
        if args.ways or args.fg_dvfs:
            # Step 8: waffle.json for p2_thermal.replay and policy_replay.py.
            # ways_off: gated ways each bank starts a record with (a way counts
            # from the record after it is empty). fg: per core [time share at the
            # low point, in a voltage ramp, event shares in them, down/up pairs];
            # a low period is counted in the record in which it ends.
            from problem2.waffle_policy import decide
            from problem2 import waffle_cb_policy
            assert args.levels == 'three', 'WaFFLe runs use the three-level hierarchy'
            way_steps = 2_000_000 // args.trace           # [WF] Interval in records
            wf = {'acc': [0.0] * CORES, 'dmiss': [0.0] * CORES, 'fetch': [0.0] * CORES, 'start': [0] * CORES,
                  'fg': [[0.0] * 5 for _ in range(CORES)]}
            waffle_log = {'interval_records': way_steps, 'miss_source': args.way_miss, 'ways_off': [], 'fg': [], 'fg_fetches': [],
                          'way_log': [], 'way_policy': args.way_policy, 'shadow_sets': args.shadow_sets}
            if args.no_way_close:
                waffle_log['no_way_close'] = True
            SH = 17                                       # stack positions 0..15 and not found
            shadow_now = lambda: [[hierarchy.ruby_system.bank_power.shadowHits(b, p) for p in range(SH)]
                                  for b in range(CORES)]
            wf['shadow'] = [[0.0] * SH for _ in range(CORES)]
            if args.l2_ways:
                # Private L2 way gating: l2_ways_off and l2_log as ways_off and
                # way_log, per core (shadow: stack positions 0..7 and not found;
                # left: blocks in gated ways, must be 0).
                from problem2 import l2_gate_policy
                L2SH = l2_gate_policy.L2_ASSOC + 1
                l2_shadow_now = lambda: [[hierarchy.ruby_system.l2_gate.shadowHits(c, p) for p in range(L2SH)]
                                         for c in range(CORES)]
                wf['l2_shadow'], wf['l2_start'] = [[0.0] * L2SH for _ in range(CORES)], [0] * CORES
                wf['l2_acc'], wf['l2_miss'] = [0.0] * CORES, [0.0] * CORES
                waffle_log.update({'l2_ways_off': [], 'l2_log': [], 'l2_shadow_sets': args.l2_shadow_sets})
            if args.drowsy_wake >= 0 or args.l2_drowsy_wake >= 0:
                # k per bank / L2 for the next interval: problem2/drowsy_policy.py
                # (way_log / l2_log entries: 'k' in force in the interval, and
                # after the way commands 'off_next' and the chosen 'k_next').
                from problem2 import drowsy_policy
            if args.drowsy_wake >= 0:
                # Drowsy LLC lines: llc_sleeping per record and bank, the
                # sleeping blocks the record starts with over the sets (way
                # equivalents, as ways_off), and llc_wakes, the wakes in the
                # record (wake energy, p2_thermal); per interval in way_log the
                # wakes (L1 requests that found their block asleep), those in
                # the shadow tags' sampled sets, and data responses from a
                # sleeping block.
                bp = hierarchy.ruby_system.bank_power
                wakes_now = lambda: [[bp.drowsyWakes(b, j) for j in range(3)] for b in range(CORES)]
                sleep_now = lambda: [bp.sleepingLines(b) / 1024 for b in range(CORES)]   # 1024 sets per bank
                wf['wakes'], wf['sleep'] = [[0.0] * 3 for _ in range(CORES)], [0.0] * CORES
                wf['rec_wakes'] = [0.0] * CORES
                d_lim = drowsy_policy.llc_limits(drowsy_policy.R, args.drowsy_wake)
                waffle_log.update({'drowsy_wake': args.drowsy_wake, 'drowsy_rule_r': drowsy_policy.R,
                                   'drowsy_limits': d_lim, 'llc_sleeping': [], 'llc_wakes': []})
                if args.drowsy_all:
                    # full model (patches/drowsy_all): llc_sleeping counts every line that is
                    # not awake and llc_wakes every power-up of a sleeping line (the
                    # controller reads both from the caches); llc_drowsy_bad per record and
                    # bank, the lines whose state differs from the rules at its end (must be 0);
                    # llc_drowsy_filling, the lines awake for a request under way at its end
                    waffle_log.update({'drowsy_all': True, 'llc_drowsy_bad': [], 'llc_drowsy_filling': []})
            if args.l2_drowsy_wake >= 0:
                # Drowsy private-L2 lines, as the LLC's: l2_sleeping and l2_wakes
                # per record and core (sleeping blocks over the L2 sets); per
                # interval in l2_log wakes, wakes_sampled, data_wakes and
                # touches_sampled (L1 requests that found their block in the
                # sampled sets).
                gate = hierarchy.ruby_system.l2_gate
                l2_wakes_now = lambda: [[gate.drowsyWakes(c, j) for j in range(4)] for c in range(CORES)]
                l2_sleep_now = lambda: [gate.sleepingLines(c) / l2_gate_policy.L2_SETS for c in range(CORES)]
                wf['l2_wakes'], wf['l2_sleep'] = [[0.0] * 4 for _ in range(CORES)], [0.0] * CORES
                wf['l2_rec_wakes'] = [0.0] * CORES
                l2_d_lim = drowsy_policy.l2_limits(drowsy_policy.R, args.l2_drowsy_wake)
                waffle_log.update({'l2_drowsy_wake': args.l2_drowsy_wake, 'l2_drowsy_rule_r': drowsy_policy.R,
                                   'l2_drowsy_limits': l2_d_lim, 'l2_sleeping': [], 'l2_wakes': []})
                if args.drowsy_all:
                    waffle_log.update({'drowsy_all': True, 'l2_drowsy_bad': [], 'l2_drowsy_filling': []})
            gates = {}
            if args.line_gate >= 0 or args.l2_line_gate >= 0:
                # Line gating (patches/line_gate), per record and LLC bank (llc_gate_*) /
                # private L2 (l2_gate_*): off, the lines that are off at the record's start
                # over the sets (way equivalents, as llc_sleeping; p2_thermal takes their
                # data-cell leakage out); kept, the empty lines kept on for a coming block
                # then; bad, the lines with a block that are off (must be 0); ups, the
                # power-ups in the record (p2_thermal charges each); waits, per record
                # [responses that waited for a power-up, the cycles they waited].
                ruby = hierarchy.ruby_system
                if args.line_gate >= 0:
                    gates['llc'] = ([c.L2cache for c in ruby.l3_controllers], 1024)   # 1024 sets per bank
                if args.l2_line_gate >= 0:
                    gates['l2'] = ([c.cache for c in ruby.l2_controllers], l2_gate_policy.L2_SETS)
                gate_lines = lambda u: [[c.gateLines(kind) / gates[u][1] for c in gates[u][0]] for kind in range(3)]
                gate_counts = lambda u: [[c.gateCount(kind) for c in gates[u][0]] for kind in (0, 2, 3)]
                waffle_log.update({'line_gate': args.line_gate, 'l2_line_gate': args.l2_line_gate})
                for u in gates:
                    # the warm-up has ended (asserted above): the counts start here
                    wf[u + '_gate'], wf[u + '_gate_n'] = gate_lines(u), gate_counts(u)
                    waffle_log.update({f'{u}_gate_{key}': [] for key in ('off', 'kept', 'bad', 'ups', 'waits')})
            if args.warmup or args.warmup_marker:
                # The controllers count from the start of the simulation, so the
                # differences start after the warm-up (without one all are 0;
                # the system does not exist yet then).
                wf['fetch'] = [hierarchy.ruby_system.bank_power.fetches(b) for b in range(CORES)]
                if args.shadow_sets:
                    wf['shadow'] = shadow_now()
                if args.l2_ways:
                    wf['l2_shadow'] = l2_shadow_now()
                if args.drowsy_wake >= 0:
                    wf['wakes'], wf['sleep'] = wakes_now(), sleep_now()
                    wf['rec_wakes'] = [w[0] for w in wf['wakes']]
                if args.l2_drowsy_wake >= 0:
                    wf['l2_wakes'], wf['l2_sleep'] = l2_wakes_now(), l2_sleep_now()
                    wf['l2_rec_wakes'] = [w[0] for w in wf['l2_wakes']]
                if args.fg_dvfs:
                    wf['fg'] = [[board.fg_dvfs.lowFreqTicks(c), board.fg_dvfs.rampTicks(c),
                                 board.fg_dvfs.lowFreqInsts(c), board.fg_dvfs.downs(c),
                                 board.fg_dvfs.misses(c)] for c in range(CORES)]

            def waffle_record():
                bpc = hierarchy.ruby_system.bank_power
                rec, k = trace.records[-1], len(waffle_log['ways_off'])
                waffle_log['ways_off'].append(wf['start'])
                if args.drowsy_wake >= 0:
                    waffle_log['llc_sleeping'].append(wf['sleep'])
                    now = [bpc.drowsyWakes(b, 0) for b in range(CORES)]
                    waffle_log['llc_wakes'].append([a - b for a, b in zip(now, wf['rec_wakes'])])
                    wf['rec_wakes'] = now
                    if args.drowsy_all:
                        waffle_log['llc_drowsy_bad'].append(
                            [c.L2cache.drowsyBad() for c in hierarchy.ruby_system.l3_controllers])
                        waffle_log['llc_drowsy_filling'].append(
                            [c.L2cache.drowsyFilling() for c in hierarchy.ruby_system.l3_controllers])
                for u in gates:
                    # the record that ended: its lines at the start and its counts; then
                    # the lines the next record starts with (nothing below changes a line)
                    for key, row in zip(('off', 'kept', 'bad'), wf[u + '_gate']):
                        waffle_log[f'{u}_gate_{key}'].append(row)
                    now = gate_counts(u)
                    ups, waits, cycles = ([a - b for a, b in zip(n, o)] for n, o in zip(now, wf[u + '_gate_n']))
                    waffle_log[f'{u}_gate_ups'].append(ups)
                    waffle_log[f'{u}_gate_waits'].append([sum(waits), sum(cycles)])
                    wf[u + '_gate'], wf[u + '_gate_n'] = gate_lines(u), now
                if args.fg_dvfs:
                    ticks, row, fetches = args.trace * CYCLE_TICKS, [], []
                    for c in range(CORES):
                        fg = board.fg_dvfs
                        now = [fg.lowFreqTicks(c), fg.rampTicks(c), fg.lowFreqInsts(c), fg.downs(c), fg.misses(c)]
                        low_f, ramp, insts, downs, misses = (a - b for a, b in zip(now, wf['fg'][c]))
                        wf['fg'][c] = now
                        low_f, ramp = min(low_f, ticks), min(ramp, low_f, ticks)
                        total = float(rec.get(f'board.processor.cores{c}.core.commitStats0.numInsts', 0))
                        ev = min(insts / total, 1.0) if total else 0.0
                        part = ramp / low_f if low_f else 0.0
                        row.append([(low_f - ramp) / ticks, ramp / ticks, ev * (1 - part), ev * part, downs])
                        fetches.append(misses)
                    waffle_log['fg'].append(row)
                    waffle_log['fg_fetches'].append(fetches)
                if args.ways:
                    ruby = 'board.cache_hierarchy.ruby_system.'
                    for b in range(CORES):
                        wf['acc'][b] += float(rec.get(f'{ruby}l3_controllers{b}.L2cache.m_demand_accesses', 0))
                        wf['dmiss'][b] += float(rec.get(f'{ruby}l3_controllers{b}.L2cache.m_demand_misses', 0))
                    if (k + 1) % way_steps == 0:
                        fetch = [bpc.fetches(b) for b in range(CORES)]
                        misses = ([a - b for a, b in zip(fetch, wf['fetch'])] if args.way_miss == 'fetch'
                                  else list(wf['dmiss']))
                        off = [bpc.waysOff(b) + (bpc.wayClosing(b) >= 0) for b in range(CORES)]
                        entry = {'record': k, 'accesses': wf['acc'], 'misses': misses, 'off': off}
                        if args.shadow_sets:
                            now = shadow_now()
                            entry['shadow'] = [[a - b for a, b in zip(n, s)] for n, s in zip(now, wf['shadow'])]
                            wf['shadow'] = now
                        if args.drowsy_wake >= 0:
                            now = wakes_now()
                            for j, key in enumerate(('wakes', 'wakes_sampled', 'data_wakes')):
                                entry[key] = [n[j] - s[j] for n, s in zip(now, wf['wakes'])]
                            wf['wakes'] = now
                        if args.way_policy == 'cb':
                            scale = 1024 // args.shadow_sets  # 1 MiB 16-way bank: 1024 sets
                            cmds = waffle_cb_policy.decide(entry['shadow'], off, scale)
                        elif args.way_policy == 'cb2':
                            window = [e['shadow'] for e in waffle_log['way_log'][-(waffle_cb_policy.WIN - 1):]]
                            cmds = waffle_cb_policy.decide_v2(window + [entry['shadow']], off,
                                                              1024 // args.shadow_sets)
                        else:
                            cmds = decide(wf['acc'], misses, off)
                        def way_cmd(b, c):
                            if args.no_way_close:
                                return False                  # logged, not carried out
                            if c == 'off':
                                return bool(bpc.wayOff(b))
                            if c == 'on':
                                return bool(bpc.wayOn(b))
                            while bpc.wayOn(b):               # 'open' (cb2): every closed way
                                pass
                            return bpc.waysOff(b) == 0
                        entry['commands'] = {str(b): [c, way_cmd(b, c)] for b, c in cmds.items()}
                        waffle_log['way_log'].append(entry)
                        if args.drowsy_wake >= 0:
                            # k per bank for the next interval, after the way commands
                            entry['k'] = [bpc.drowsyAwake(b) for b in range(CORES)]
                            entry['off_next'] = [bpc.waysOff(b) + (bpc.wayClosing(b) >= 0) for b in range(CORES)]
                            window = [e['shadow'] for e in waffle_log['way_log'][-waffle_cb_policy.WIN:]]
                            entry['k_next'] = drowsy_policy.decide_k(window, entry['off_next'], 1024 // args.shadow_sets,
                                                                     *d_lim, 16)
                            for b, kb in enumerate(entry['k_next']):
                                bpc.setDrowsyAwake(b, kb)
                        wf['acc'], wf['dmiss'], wf['fetch'] = [0.0] * CORES, [0.0] * CORES, fetch
                wf['start'] = [bpc.waysOff(b) for b in range(CORES)]
                if args.drowsy_wake >= 0:
                    wf['sleep'] = sleep_now()
                if args.l2_ways:
                    gate = hierarchy.ruby_system.l2_gate
                    waffle_log['l2_ways_off'].append(wf['l2_start'])
                    if args.l2_drowsy_wake >= 0:
                        waffle_log['l2_sleeping'].append(wf['l2_sleep'])
                        now = [gate.drowsyWakes(c, 0) for c in range(CORES)]
                        waffle_log['l2_wakes'].append([a - b for a, b in zip(now, wf['l2_rec_wakes'])])
                        wf['l2_rec_wakes'] = now
                        if args.drowsy_all:
                            waffle_log['l2_drowsy_bad'].append(
                                [c.cache.drowsyBad() for c in hierarchy.ruby_system.l2_controllers])
                            waffle_log['l2_drowsy_filling'].append(
                                [c.cache.drowsyFilling() for c in hierarchy.ruby_system.l2_controllers])
                    for c in range(CORES):
                        l2 = f'board.cache_hierarchy.ruby_system.l2_controllers{c}.cache.'
                        wf['l2_acc'][c] += float(rec.get(l2 + 'm_demand_accesses', 0))
                        wf['l2_miss'][c] += float(rec.get(l2 + 'm_demand_misses', 0))
                    if (k + 1) % way_steps == 0:
                        now = l2_shadow_now()
                        shadow = [[a - b for a, b in zip(n, s)] for n, s in zip(now, wf['l2_shadow'])]
                        wf['l2_shadow'] = now
                        off = [gate.waysOff(c) + (gate.wayClosing(c) >= 0) for c in range(CORES)]
                        window = [e['shadow'] for e in waffle_log['l2_log'][-(waffle_cb_policy.WIN - 1):]]
                        cmds = l2_gate_policy.decide_l2(window + [shadow], off,
                                                        l2_gate_policy.L2_SETS // args.l2_shadow_sets)
                        def l2_cmd(c, cmd):
                            if args.no_way_close:
                                return False                  # logged, not carried out
                            if cmd == 'off':
                                return bool(gate.wayOff(c))
                            while gate.wayOn(c):              # 'open': every closed way
                                pass
                            return gate.waysOff(c) == 0
                        l2_extra = {}
                        if args.l2_drowsy_wake >= 0:
                            now = l2_wakes_now()
                            for j, key in enumerate(('wakes', 'wakes_sampled', 'data_wakes', 'touches_sampled')):
                                l2_extra[key] = [n[j] - s[j] for n, s in zip(now, wf['l2_wakes'])]
                            wf['l2_wakes'] = now
                        waffle_log['l2_log'].append({
                            'record': k, 'accesses': wf['l2_acc'], 'misses': wf['l2_miss'], 'off': off,
                            'shadow': shadow, 'left': [gate.gatedBlocks(c) for c in range(CORES)],
                            'commands': {str(c): [cmd, l2_cmd(c, cmd)] for c, cmd in cmds.items()}, **l2_extra})
                        if args.l2_drowsy_wake >= 0:
                            # k per L2 for the next interval, after the way commands
                            e2 = waffle_log['l2_log'][-1]
                            e2['k'] = [gate.drowsyAwake(c) for c in range(CORES)]
                            e2['off_next'] = [gate.waysOff(c) + (gate.wayClosing(c) >= 0) for c in range(CORES)]
                            window = [e['shadow'] for e in waffle_log['l2_log'][-waffle_cb_policy.WIN:]]
                            e2['k_next'] = drowsy_policy.decide_k(window, e2['off_next'],
                                                                  l2_gate_policy.L2_SETS // args.l2_shadow_sets,
                                                                  *l2_d_lim, l2_gate_policy.L2_ASSOC)
                            for c, kc in enumerate(e2['k_next']):
                                gate.setDrowsyAwake(c, kc)
                        wf['l2_acc'], wf['l2_miss'] = [0.0] * CORES, [0.0] * CORES
                    wf['l2_start'] = [gate.waysOff(c) for c in range(CORES)]
                    if args.l2_drowsy_wake >= 0:
                        wf['l2_sleep'] = l2_sleep_now()
        ended = False
        while left != 0 and not ended:
            first = len(trace.records) if trace else 0
            for _ in range(steps):
                simulator.run()
                trace = trace or make_trace()
                saved = list(m5.stats.outputList)
                m5.stats.outputList[:] = [trace] + (saved if args.trace_check else [])
                m5.stats.dump()
                m5.stats.outputList[:] = saved
                m5.stats.reset()
                if events[-1]['event'] == 'roi_end':
                    ended = True
                    break
                bank_log.append(bank_start)
                if args.gdvfs is not None:
                    gdvfs_step()
                if args.ways or args.fg_dvfs:
                    waffle_record()
                if args.policy:
                    bank_start = bank_states_now()
                if 'end' in marker_hits:
                    ended = True        # this record stops at the end marker
                    break
            record('interval_end', simulator.get_last_exit_event_cause())
            if args.ways or args.fg_dvfs:
                (output / 'waffle.json').write_text(json.dumps(waffle_log) + '\n')
            if args.policy and not ended:
                entry = policy_command(policy, policy_log, trace_window(trace.records[first:]))
                print('P2_POLICY ' + json.dumps({k: entry[k] for k in entry if k != 'accesses'}),
                      flush=True)
                bank_start = bank_states_now()
            if args.policy:
                (output / 'banks.json').write_text(json.dumps(bank_log) + '\n')
            del trace.records[:first]     # keep only the current T in memory
            left -= 1
        trace.close()
        if args.fg_dvfs and hasattr(board.fg_dvfs, 'lowFreqCycles'):
            # Whole-run totals per core (warm-up included) for the clock check:
            # core cycles in the low periods against their time at 1.2 GHz.
            fg = board.fg_dvfs
            (output / 'fg_totals.json').write_text(json.dumps({
                k: [getattr(fg, k)(c) for c in range(CORES)]
                for k in ['lowFreqTicks', 'lowFreqCycles', 'downs', 'misses']}) + '\n')
    elif args.interval:
        # One stats dump per T cycles (the policy interval). Stops at ROI end or
        # after --measure ticks. bank_dist.py and c1.py read the dumps.
        # The checkpoint is restored inside the first run(), so count intervals
        # instead of comparing against curTick() taken before it.
        simulator.set_max_ticks(args.interval * CYCLE_TICKS)
        left = -(-args.measure // (args.interval * CYCLE_TICKS)) if args.measure else -1
        rng = random.Random(1)
        if args.policy:
            from gdp_policy import Mesh, P1Policy, P2Policy
            policy = (P1Policy if args.policy == 'p1' else P2Policy)(Mesh(4, 4))
            policy_log = []
        while left != 0:
            simulator.run()
            m5.stats.dump()
            if args.policy:
                entry = policy_command(policy, policy_log)
            m5.stats.reset()
            record('interval_end', simulator.get_last_exit_event_cause())
            if events[-2]['event'] == 'roi_end' or 'end' in marker_hits:
                break
            if args.policy:
                print('P2_POLICY ' + json.dumps({k: entry[k] for k in entry if k != 'accesses'}),
                      flush=True)
            if args.bank_test:
                print('P2_BANK ' + bank_test_command(rng), flush=True)
            if args.way_test:
                print('P2_WAY ' + way_test_command(rng), flush=True)
            if args.l2_way_test:
                print('P2_L2WAY ' + l2_way_test_command(rng), flush=True)
            left -= 1
    else:
        # run(max_ticks) is per call and sticks, so reset it when running to ROI end
        simulator.set_max_ticks(args.measure or m5.MaxTick)
        simulator.run()
        m5.stats.dump()
    record('measure_end')
