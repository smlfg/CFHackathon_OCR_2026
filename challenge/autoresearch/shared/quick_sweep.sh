#!/bin/zsh
# quick_sweep.sh "<label>" "<TABLESALT_OCR_VARIANTS>" — candidate on R1 (3301) + R2 (3302) + OOD, paired vs baseline
R=/Users/samuelfleig/Projects/01_WORK/tablesalt; AR=$R/challenge/autoresearch; SEED=$AR/wt-ts/challenge/autoresearch/coral/seed; PY=$R/.venv/bin/python
L=$1; V=$2; O=$AR/runs/preds/sweep/$L; mkdir -p $AR/runs/sweep
line="$L"
for s in 3301 3302; do
  TABLESALT_OCR_VARIANTS=$V $AR/shared/run_pred.sh $SEED $R/data/lab_r$s $O/r$s
  line="$line | r$s $($PY $AR/shared/paired.py --gt $R/data/lab_r$s --a $AR/runs/preds/baseline/lab_r$s --b $O/r$s --out $AR/runs/sweep/${L}_r$s.json | python3 -c 'import json,sys;r=json.load(sys.stdin);print(f"{r[\"delta\"]:+.4f} ci{r[\"ci95\"]} +{r[\"improved\"]}/-{r[\"worsened\"]}")') $(awk '/real/{printf "%.2fs/t", $1/96}' $O/r$s.time)"
done
TABLESALT_OCR_VARIANTS=$V $PY $AR/shared/ood.py run $SEED $O/ood
line="$line | OOD $($PY $AR/shared/ood.py pair $AR/runs/preds/ood/baseline $O/ood --out $AR/runs/sweep/${L}_ood.json | python3 -c 'import json,sys;r=json.load(sys.stdin);print(f"{r[\"delta_teds\"]:+.4f} +{r[\"improved\"]}/-{r[\"worsened\"]}")')"
echo $line
