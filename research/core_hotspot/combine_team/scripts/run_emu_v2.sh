# bash run_emu_v2.sh : emu_combo.py (v2 cut) for 5 GDVFS apps x {team, L2L_10} at s_app of calib_v2.json, detached
# (setsid nohup; outputs in p2check/combine_team/emu_v2/, logs in logs_v2/). L2L_10 and team at s 0 are the
# layout_bound / v1 emu values (no drowsy cut, the cut formula does not enter).
S=$(dirname $(readlink -f $0)); TR=~/projects/swe3021-toolchain; W=$TR/p2check/combine_team
cd $W; source $TR/venv/bin/activate; mkdir -p logs_v2
for a in swaptions blackscholes freqmine bodytrack streamcluster; do
  sa=$(python3 -c "import json;print(json.load(open('calib_v2.json'))['$a']['s'])")
  for l in team gen/L2L_10_${a}_stock; do
    pgrep -f "emu_combo.py .* $a gdvfs $l $sa" >/dev/null && { echo "running $a $l"; continue; }
    setsid nohup python3 $S/emu_combo.py $TR/p2check/c6_gating $a gdvfs $l $sa > logs_v2/emu_${a}_${l//\//_}_$sa.log 2>&1 < /dev/null &
    echo "start $a $l $sa"
  done
done
