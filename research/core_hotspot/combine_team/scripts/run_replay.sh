# combine_team: team-protocol replay (rc_thermal 0.14, team branch e65c139 power model) of 8 apps x {base, cb-drowsy}
# on {team, L2L_10} floorplans. Usage:
#   bash run_replay.sh                    all 16 (app, policy) jobs, NJ at a time (default 8)
#   APPS="bodytrack" POLS="cb-drowsy" bash run_replay.sh
# Runs:   base      = $P/rconv_sweep/stage/<app>_base (HF LoopPoint base runs = the team's base runs, same cycles)
#         cb-drowsy = $P/combine_team/team_runs/<app>_cb-drowsy (files from the team, README 6)
# Inputs: base = $P/rconv_sweep/inputs/<app>_base (made already); cb-drowsy = $P/combine_team/inputs/<app>_cb-drowsy
#         (made by the first replay of the run, one record at a time).
# Out:    $P/combine_team/replay/<app>_<pol>_<layout>/{st,th,summary.json}, logs in $P/combine_team/replay/logs/.
# A job (app, pol) runs team then L2L_10 one after the other (the second reuses the inputs); finished outputs
# (summary.json) are skipped; a half-made output folder is moved to replay/failed/.
S=$(dirname $(readlink -f $0)); TR=~/projects/swe3021-toolchain; P=$TR/p2check; W=$P/combine_team
LB=$(readlink -f $S/../../layout_bound)
CODE=${CODE:-$W/teamcode_e65c139}; E=${E:-$P/rconv_sweep/hf/pw/energy}; RC=${RC:-0.14}
APPS=${APPS:-"blackscholes bodytrack canneal dedup fluidanimate freqmine streamcluster swaptions"}
POLS=${POLS:-"base cb-drowsy"}; LAYOUTS=${LAYOUTS:-"team L2L_10"}
source $TR/venv/bin/activate
mkdir -p $W/replay/logs $W/replay/failed $W/inputs
job() {
  a=$1; pol=$2
  if [ $pol = base ]; then R=$P/rconv_sweep/stage/${a}_base; I=$P/rconv_sweep/inputs/${a}_base
  else R=$W/team_runs/${a}_$pol; I=$W/inputs/${a}_$pol; fi
  for f in power.txt.gz waffle.json; do
    [ $pol = base ] && [ $f = waffle.json ] && continue
    [ -f $R/$f ] || { echo "$a $pol: missing $R/$f"; return 1; }
  done
  if [ ! -f $R/config.json ]; then
    echo "$a $pol: no config.json in $R; p2_mcpat needs one -> copying $P/restore_check_lp_blackscholes/config.json (as rconv_sweep did)"
    cp $P/restore_check_lp_blackscholes/config.json $R/config.json.fallback && ln -sfn config.json.fallback $R/config.json
  fi
  for l in $LAYOUTS; do
    O=$W/replay/${a}_${pol}_$l
    [ -f $O/summary.json ] && { echo "$a $pol $l: done"; continue; }
    [ -e $O ] && mv $O $W/replay/failed/$(basename $O).$(date +%s)
    lay=""; [ $l != team ] && lay="--layout $LB/layouts/gen/${l}_${a}_stock.json"
    /usr/bin/time -f "%e s %M KB" python3 $S/replay_team.py --code $CODE --run $R --energy $E --out $O --rc $RC \
      --inputs $I $lay > $W/replay/logs/${a}_${pol}_$l.log 2>&1
    echo "$a $pol $l rc=$? $(tail -n1 $W/replay/logs/${a}_${pol}_$l.log | cut -c1-200)"
  done
}
export -f job; export S P W LB CODE E RC LAYOUTS
for a in $APPS; do for pol in $POLS; do echo "$a $pol"; done; done | xargs -P ${NJ:-8} -L 1 bash -c 'job $0 $1'
python3 $S/summ_replay.py $W/replay $CODE $W/combo_v2.jsonl > $W/replay/table_replay.md && cat $W/replay/table_replay.md
