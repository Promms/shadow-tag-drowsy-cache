# bash run_emu.sh : emu_combo.py for 5 GDVFS apps x {team, L2L_10} x {s 0, s_app (calib.json)}, 10 at a time
S=$(dirname $(readlink -f $0)); TR=~/projects/swe3021-toolchain; W=$TR/p2check/combine_team
cd $W; source $TR/venv/bin/activate
for a in swaptions blackscholes freqmine bodytrack streamcluster; do
  sa=$(python3 -c "import json;print(json.load(open('calib.json'))['$a']['s'])")
  for l in team gen/L2L_10_${a}_stock; do for s in 0 $sa; do echo "$a $l $s"; done; done
done > jobs_emu.txt
mkdir -p logs
cat jobs_emu.txt | xargs -P ${NP:-10} -L 1 bash -c 'python3 '$S'/emu_combo.py '$TR'/p2check/c6_gating $0 gdvfs $1 $2 > logs/emu_$0_${1//\//_}_$2.log 2>&1; echo "$0 $1 $2 rc=$?"'
