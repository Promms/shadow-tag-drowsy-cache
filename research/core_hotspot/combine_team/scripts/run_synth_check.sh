# bash run_synth_check.sh : synthetic cb-drowsy plumbing check (README 6.2): blackscholes base + constant sleeping lines (s of calib_v2.json), team and L2L_10
P=~/projects/swe3021-toolchain/p2check; W=$P/combine_team/replay_check; S=/mnt/c/Users/user/orca/workspaces/swe3021-multicore-thermal/weakfish/research/core_hotspot
source ~/projects/swe3021-toolchain/venv/bin/activate; cd $W
a=blackscholes; s=$(python3 -c "import json;print(json.load(open('$P/combine_team/calib_v2.json'))['$a']['s'])")
[ -d $W/synth_${a} ] || python3 $S/combine_team/scripts/make_synth.py $P/rconv_sweep/stage/${a}_base $W/synth_${a} $s
for l in team L2L_10; do
  lay=""; [ $l != team ] && lay="--layout $S/layout_bound/layouts/gen/L2L_10_${a}_stock.json"
  setsid nohup python3 $S/combine_team/scripts/replay_team.py --code $P/combine_team/teamcode_e65c139 --run $W/synth_${a} \
    --energy $P/rconv_sweep/hf/pw/energy --out $W/${a}_synth_$l --inputs $P/rconv_sweep/inputs/${a}_base $lay > ${a}_synth_$l.log 2>&1 < /dev/null &
done
sleep 3; ls $W
