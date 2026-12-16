# bash run_emu_d.sh : L2L_10 + drowsy emulation jobs (s from calib.json) not running and not done, detached (setsid nohup)
S=$(dirname $(readlink -f $0)); TR=~/projects/swe3021-toolchain; W=$TR/p2check/combine_team
cd $W; source $TR/venv/bin/activate
for a in swaptions blackscholes freqmine bodytrack streamcluster; do
  sa=$(python3 -c "import json;print(json.load(open('calib.json'))['$a']['s'])")
  l=gen/L2L_10_${a}_stock; d=emu/${a}_gen_L2L_10_${a}_stock_s$(python3 -c "print(f'{$sa:.3f}')")
  if [ -f $d/emu.json ] || pgrep -f "emu_combo.py .* $l $sa" >/dev/null; then echo "skip $a"; continue; fi
  echo "start $a $sa"
  setsid nohup python3 $S/emu_combo.py $TR/p2check/c6_gating $a gdvfs $l $sa > logs/emu_${a}_${l//\//_}_$sa.log 2>&1 < /dev/null &
done
sleep 2; pgrep -af emu_combo.py | grep python3 | awk '{print $5, $7, $8}'
