# bash run_L2_after_emu.sh <app> <design> : wait until emu_layout.py for gen/<design>_<app>_stock has finished (its
# start.steady is the last iteration), then run_L2.sh <app> <design>.
a=$1; l=$2
while pgrep -f "emu_layout.py .* $a gdvfs gen/${l}_${a}_stock" > /dev/null; do sleep 60; done
exec bash $(dirname $(readlink -f $0))/run_L2.sh $a $l
