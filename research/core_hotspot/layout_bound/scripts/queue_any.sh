# bash queue_any.sh <list file> <log name> [NJ] : detached queue; each line is a command (relative to this scripts dir),
# NJ at once (default 5). Log: $D/<log name>.
D=~/projects/swe3021-toolchain/p2check/layout_bound; S=$(dirname $(readlink -f $0)); F=$(readlink -f $1); G=$D/$2
cd $D && setsid nohup bash -c "tr -d '\r' < $F | grep -v '^#' | grep . | xargs -P ${3:-5} -I CMD bash -c 'echo \$(date -Is) start CMD >> $G; cd $S && bash CMD; echo \$(date -Is) end CMD >> $G'; echo \$(date -Is) DONE >> $G" > /dev/null 2>&1 < /dev/null &
sleep 3
