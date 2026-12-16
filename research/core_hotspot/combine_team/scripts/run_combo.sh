# bash run_combo.sh : calib + eval in ~/projects/swe3021-toolchain/p2check/combine_team
S=$(dirname $(readlink -f $0)); W=~/projects/swe3021-toolchain/p2check/combine_team
mkdir -p $W; cd $W; source ~/projects/swe3021-toolchain/venv/bin/activate
[ -f calib.json ] || NJ=${NJ:-8} python3 $S/combo.py calib calib.json || exit 1
cat calib.json
NJ=${NJ:-16} python3 $S/combo.py eval calib.json combo.jsonl
