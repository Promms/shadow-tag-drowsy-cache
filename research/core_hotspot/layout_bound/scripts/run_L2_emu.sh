# bash run_L2_emu.sh <app> <design> : emu_layout.py GDVFS start state for gen/<design>_<app>_stock (15 iterations,
# last iteration's start.steady), then run_L2.sh <app> <design>. Log of the emu step: $D/emu_<design>_<app>.log.
a=$1; l=$2; S=$(dirname $(readlink -f $0)); TR=~/projects/swe3021-toolchain; D=$TR/p2check/layout_bound
source $TR/venv/bin/activate
python3 $S/emu_layout.py $TR/p2check/c6_gating $a gdvfs gen/${l}_${a}_stock > $D/emu_${l}_$a.log 2>&1 || { echo "emu rc=$?"; exit 1; }
exec bash $S/run_L2.sh $a $l
