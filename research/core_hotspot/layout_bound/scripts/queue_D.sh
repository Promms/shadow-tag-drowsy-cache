# bash queue_D.sh <list file> [NJ] : detached queue of delay runs; each line: app tag options...
D=~/projects/swe3021-toolchain/p2check/layout_bound; S=$(dirname $(readlink -f $0)); F=$(readlink -f $1)
cd $D && setsid nohup bash -c "tr -d '\r' < $F | grep -v '^#' | grep . | xargs -P ${2:-5} -L 1 bash -c 'echo \$(date -Is) start \$0 \$1 >> $D/queue_D.log; bash $S/run_D.sh \"\$0\" \"\$@\"; echo \$(date -Is) end \$0 \$1 >> $D/queue_D.log'; echo \$(date -Is) DONE \$(basename $F) >> $D/queue_D.log" > /dev/null 2>&1 < /dev/null &
sleep 3
