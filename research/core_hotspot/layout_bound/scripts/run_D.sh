# bash run_D.sh <app> <tag> <extra p2_fs options...> : delay sensitivity, no GDVFS. Same binary (gem5-c6), checkpoint,
# markers and options as the HF base run; only the extra options differ (repoX = 4e397f9: --o3-delay, --alu-slow,
# --router-latency, --op-lat-add). Reference: HF base cycles.
set -u
a=$1; t=$2; shift 2; TR=~/projects/swe3021-toolchain; P=$TR/p2check; D=$P/layout_bound; G=$TR/gem5-c6
ck=$P/ckpt/lp_three_${a}_simlarge; o=$D/runs_D/${a}_$t
tm=$(python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print('--warmup-marker', d['warmup_marker'], '--end-marker', d['end_marker'])" $ck/lp_marks.json) || exit 1
[ -e $o ] && { echo "$o exists"; exit 1; }
mkdir -p $D/runs_D; cd $G
/usr/bin/time -f "%e s %M KB" build/X86_P2/gem5.opt -d $o --stats-file=stats.txt.gz $D/repoX/problem2/gem5/p2_fs.py three restore \
  --workload $a --size simlarge --checkpoint $ck $tm --interval 5000000 --trace 100000 --trace-check --lru "$@" > $o.log 2>&1
echo "rc=$?" >> $o.log
