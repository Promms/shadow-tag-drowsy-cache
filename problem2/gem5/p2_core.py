"""Problem 2 O3 core (plan section 2).

Haswell values from configs/core_haswell.json, with WaFFLe's ROB 200 and an
8-wide pipeline. The registers (168/168) and the FU pool stay Haswell: on
x86 gem5 the architectural and microcode registers take 38 int and about
56 FP registers, so WaFFLe's 80/72 would leave almost nothing to rename.
"""
import json
from pathlib import Path

from m5.objects import FUDesc, FUPool, OpDesc

SPEC = json.loads((Path(__file__).resolve().parents[2] / 'configs/core_haswell.json').read_text())
WIDTHS = ('fetchWidth', 'decodeWidth', 'renameWidth', 'dispatchWidth',
          'issueWidth', 'wbWidth', 'commitWidth')


def configure_core(core, rename_width=8, issue_width=8, op_lat_add=None, delay_add=None, alu_slow=0):
    """Apply the P2 values to one BaseO3CPU. rename_width / issue_width set
    renameWidth / issueWidth only (default 8 = the P2 core; the other widths
    stay 8). op_lat_add {opClass: cycles} adds to that op class's latency
    (research/core_hotspot/layout_bound wire-delay sensitivity; default none).
    delay_add {BaseO3CPU delay parameter: cycles} adds to those pipeline delays; alu_slow K splits the
    integer ALU unit into 4-K at the normal latency and K at +1 (layout_bound; defaults change nothing).
    Note: the O3 FUPool uses one latency per op class (the max over its FUs), so any K > 0 gives every
    IntAlu op +1, the same as op_lat_add {'IntAlu': 1}."""
    op_lat_add = op_lat_add or {}
    for name, value in SPEC['o3'].items():
        setattr(core, name, value)
    core.numROBEntries = 200
    for name in WIDTHS:
        setattr(core, name, 8)
    core.renameWidth = rename_width
    core.issueWidth = issue_width
    core.instQueues[0].numEntries = SPEC['iq_entries']
    units = []
    for unit in SPEC['fu_pool']:
        counts = [(unit['count'], 0)]
        if alu_slow and [op for op, _, _ in unit['ops']] == ['IntAlu']:
            counts = [(unit['count'] - alu_slow, 0), (alu_slow, 1)]
        for count, extra in counts:
            units.append(FUDesc(count=count,
                                opList=[OpDesc(opClass=op, opLat=lat + op_lat_add.get(op, 0) + extra, pipelined=pipelined)
                                        for op, lat, pipelined in unit['ops']]))
    core.instQueues[0].fuPool = FUPool(FUList=units)
    for name, cycles in (delay_add or {}).items():
        setattr(core, name, int(getattr(core, name)) + cycles)
    predictor = core.branchPred.conditionalBranchPred
    assert type(predictor).__name__ == SPEC['conditional_branch_predictor']['type']
    for name, value in SPEC['conditional_branch_predictor']['params'].items():
        setattr(predictor, name, value)
    core.mmu.itb.size = SPEC['itlb_entries']
    core.mmu.dtb.size = SPEC['dtlb_entries']
