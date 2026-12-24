#!/bin/bash
# build rule roots for mean and sum from what is available, then run the pipeline
set -e
cd /home/user/v2/Experiments
PY=/home/user/venv/bin/python
for RULE in mean sum; do
  ROOT=/home/user/results_v5/rule_$RULE
  rm -rf $ROOT; mkdir -p $ROOT/stats
  SYN=/home/user/results_v5/synthetic; [ -d $SYN ] && ls $SYN/audit_v5_*.json >/dev/null 2>&1 || SYN=/home/user/results_v4/synthetic
  ARGS="--synth $SYN"
  ls /home/user/results_v5/etbert/etbert_v5_*.json >/dev/null 2>&1 && ARGS="$ARGS --etbert /home/user/results_v5/etbert"
  ls /home/user/results_v5/yatc/yatc_v5_*.json >/dev/null 2>&1 && ARGS="$ARGS --yatc /home/user/results_v5/yatc"
  ls /home/user/results_v5/e5/e5v5_*.json >/dev/null 2>&1 && ARGS="$ARGS --e5 /home/user/results_v5/e5"
  $PY analysis/derive_rule_root.py $RULE $ROOT --real5 /home/user/results_v5/real --real4 /home/user/results_v4/real $ARGS
  # not yet rerun: fall back to round-4 files (mean rule) so the pipeline runs
  [ -d $ROOT/etbert ] || cp -r /home/user/results_v4/etbert $ROOT/
  [ -d $ROOT/yatc ] || cp -r /home/user/results_v4/yatc $ROOT/
  [ -d $ROOT/e5 ] || cp -r /home/user/results_v4/e5 $ROOT/
  cp /home/user/results_v4/stats/r4_fixed20.json /home/user/results_v4/stats/sens_yatc_v3.* $ROOT/stats/
  cp /home/user/results_v4/etbert_native_rescored.json $ROOT/ 2>/dev/null || true
  /home/user/ms/scripts/run_rule_pipeline.sh $ROOT /home/user/results_v5/tex_$RULE /home/user/results_v5/tex_$RULE/supplementary_body.tex
done
echo ALL DONE
