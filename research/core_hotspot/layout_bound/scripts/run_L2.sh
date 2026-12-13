# bash run_L2.sh <app> <design> : gem5 GDVFS (74.5 C, team rule) with the online thermal model on a sub-unit floorplan
# (layout.install via p2_fs --layout, per-app spec layouts/gen/<design>_<app>_stock.json) or the team floorplan
# (design 'team'). Same binary (gem5-c6), checkpoint, markers, energy model, r_convec 0.15, stock, LRU as run_L.sh.
# Start: that floorplan's GDVFS state from emu_layout.py (last iteration).
set -u
a=$1; l=$2; TR=~/projects/swe3021-toolchain; P=$TR/p2check; D=$P/layout_bound; G=$TR/gem5-c6
ck=$P/ckpt/lp_three_${a}_simlarge; o=$D/runs_L/${a}_$l; lim=74.5
if [ $l = team ]; then st=$D/emu/${a}_gdvfs_team/start.steady; lay=""
else st=$D/emu/${a}_gdvfs_gen_${l}_${a}_stock/start.steady; lay="--layout $D/repoY/research/core_hotspot/layout_bound/layouts/gen/${l}_${a}_stock.json"; fi
tm=$(python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print('--warmup-marker', d['warmup_marker'], '--end-marker', d['end_marker'])" $ck/lp_marks.json) || exit 1
[ -e $o ] && { echo "$o exists"; exit 1; }
[ -f $st ] || { echo "no start $st"; exit 1; }
mkdir -p $D/runs_L; cd $G
/usr/bin/time -f "%e s %M KB" build/X86_P2/gem5.opt -d $o --stats-file=stats.txt.gz $D/repoY/problem2/gem5/p2_fs.py three restore \
  --workload $a --size simlarge --checkpoint $ck $tm --interval 5000000 --trace 100000 --trace-check --lru \
  --gdvfs $lim --thermal-start $st --energy $P/rconv_sweep/hf/pw/energy $lay > $o.log 2>&1
echo "rc=$?" >> $o.log
