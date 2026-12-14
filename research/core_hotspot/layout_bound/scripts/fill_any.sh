# bash fill_any.sh <list file> <log name> [NJ] : detached slot filler. Starts the next line (a command run from this
# scripts dir) whenever fewer than NJ (default 5) gem5.opt processes are running (all users), then waits 5 min so the
# new job's gem5 is counted before the next check.
D=~/projects/swe3021-toolchain/p2check/layout_bound; S=$(dirname $(readlink -f $0)); F=$(readlink -f $1); G=$D/$2; N=${3:-5}
cd $D && setsid nohup bash -c "tr -d '\r' < $F | grep -v '^#' | grep . | { while read -r CMD; do
  while [ \$(pgrep -c gem5.opt) -ge $N ]; do sleep 120; done
  echo \$(date -Is) start \$CMD >> $G; (cd $S && bash \$CMD; echo \$(date -Is) end \$CMD >> $G) < /dev/null & sleep 300; done
  wait; echo \$(date -Is) DONE >> $G; }" > /dev/null 2>&1 < /dev/null &
sleep 3
