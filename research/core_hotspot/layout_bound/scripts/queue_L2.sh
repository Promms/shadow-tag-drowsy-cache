# bash queue_L2.sh [NJ] : detached queue of the L2S_10 GDVFS runs (5 apps) + streamcluster team (NJ default 5).
D=~/projects/swe3021-toolchain/p2check/layout_bound; S=$(dirname $(readlink -f $0))
cd $D && setsid nohup bash -c "printf '%s\n' 'streamcluster team' 'streamcluster L2S_10' 'swaptions L2S_10' 'blackscholes L2S_10' 'freqmine L2S_10' 'bodytrack L2S_10' | xargs -P ${1:-5} -L 1 bash -c 'echo \$(date -Is) start \$0 \$1 >> $D/queue_L2.log; bash $S/run_L2.sh \$0 \$1; echo \$(date -Is) end \$0 \$1 >> $D/queue_L2.log'; echo \$(date -Is) DONE >> $D/queue_L2.log" > /dev/null 2>&1 < /dev/null &
sleep 3
