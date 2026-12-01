#!/bin/zsh
# run_pred.sh <code_dir> <dataset_dir> <pred_out>  — flatten images, run tablesalt pipeline, time it
set -e
CODE=$1; GT=$2; OUT=$3; R=/Users/samuelfleig/Projects/01_WORK/tablesalt
FLAT=$(mktemp -d); rm -rf $OUT; mkdir -p $OUT
$R/.venv/bin/python -c "import sys;sys.path.insert(0,'$R');import flatten_dataset as f;f.flatten(__import__('pathlib').Path('$GT'),__import__('pathlib').Path('$FLAT'))" >/dev/null
cd $CODE && /usr/bin/time -l $R/.venv-lab/bin/python predict.py $FLAT $OUT 2> $OUT.time >/dev/null
rm -rf $FLAT
