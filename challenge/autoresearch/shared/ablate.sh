#!/bin/zsh
# ablate.sh — E1..E4 baseline ablations on analysis seeds; paired vs frozen baseline. Logged to runs/ablation/
R=/Users/samuelfleig/Projects/01_WORK/tablesalt; AR=$R/challenge/autoresearch; SEED=$AR/wt-ts/challenge/autoresearch/coral/seed
SP=/private/tmp/claude-501/-Users-samuelfleig-Projects-01-WORK-tablesalt/9045411f-a355-4a26-9461-d7a962e995a9/scratchpad/abl
OUT=$AR/runs/ablation; mkdir -p $OUT; rm -rf $SP; mkdir -p $SP
cp -R $SEED $SP/E2; sed -i '' 's/rectify_min_rows: int = 5 /rectify_min_rows: int = 999 /' $SP/E2/tablesalt/config.py
cp -R $SEED $SP/E3; sed -i '' 's/label_min_score: float = 60.0/label_min_score: float = 101.0/; s/row_label_min_score: float = 40.0/row_label_min_score: float = 101.0/; s/group_min_score: float = 30.0/group_min_score: float = 101.0/' $SP/E3/tablesalt/config.py
grep -c "999 \|101.0" $SP/E2/tablesalt/config.py $SP/E3/tablesalt/config.py
for s in 3101 3102 3103 3104; do
  GT=$R/data/lab_r$s
  for E in E1 E2 E3 E4; do
    CODE=$SEED; V=""
    [[ $E == E1 ]] && V="1:3:7"; [[ $E == E4 ]] && V="1:0:7,3:0:7,2:0:7"
    [[ $E == E2 || $E == E3 ]] && CODE=$SP/$E
    TABLESALT_OCR_VARIANTS=${V:-1:3:7,3:0:7,2:0:7} $AR/shared/run_pred.sh $CODE $GT $AR/runs/preds/abl/$E/lab_r$s
    echo "$E lab_r$s wall=$(grep real $AR/runs/preds/abl/$E/lab_r$s.time | awk '{print $1}') $($R/.venv/bin/python $AR/shared/paired.py --gt $GT --a $AR/runs/preds/baseline/lab_r$s --b $AR/runs/preds/abl/$E/lab_r$s --out $OUT/${E}_r$s.json)"
  done
done
