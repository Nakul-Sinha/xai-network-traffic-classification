#!/bin/bash
# Round 5: regenerate every round-4 statistic and table on one results tree (one byte-to-field rule).
# usage: run_rule_pipeline.sh ROOT TEX_OUT_DIR SUPP_TEX
set -e
ROOT=$1; TEX=$2; SUPP=$3
PY=/home/user/venv/bin/python
export PYTHONWARNINGS=ignore
S=/home/user/ms/scripts
mkdir -p $ROOT/stats $ROOT/tables $TEX
cd /home/user/v2/Experiments
$PY $S/r4_analysis.py $ROOT/real real_v4 $ROOT/stats/r4 > $ROOT/stats/_r4.log
$PY $S/stats_v4.py $ROOT/real --out $ROOT/stats/stats_v4 > $ROOT/stats/_stats.log
$PY $S/sens_v4.py $ROOT/real $ROOT/stats/sens_v4 > $ROOT/stats/_sens.log
$PY $S/r4_extras.py $ROOT/real $ROOT/stats/extras > $ROOT/stats/_extras.log
$PY $S/oracle_other_v4.py $ROOT $ROOT/stats/oracle_other.json > $ROOT/stats/_oracle.log
[ -d $ROOT/e5 ] && ls $ROOT/e5/e5v4_*.json >/dev/null 2>&1 && $PY $S/e5_summary_v4.py $ROOT/e5 $ROOT/stats/e5_summary > $ROOT/stats/_e5.log
cd $S
RESULTS4=$ROOT OUT=$ROOT/tables $PY make_tables_v4.py > $ROOT/stats/_tables.log
$PY make_tex_v5.py $ROOT $TEX > $ROOT/stats/_tex.log
$PY make_figs_v4.py $ROOT $TEX > $ROOT/stats/_figs.log
$PY make_supplementary_v5.py $ROOT $SUPP > $ROOT/stats/_supp.log
$PY facts_v4.py $ROOT > $ROOT/stats/facts.txt
echo "pipeline done for $ROOT"
