#!/bin/zsh
# replicate.sh <axis>  — every graded commit of that axis, re-run grader-side on analysis seeds 3101-3104,
# paired vs frozen baseline. Agents never see this. Output: runs/replication/<axis>_<evalno>_r<seed>.json
R=/Users/samuelfleig/Projects/01_WORK/tablesalt; AR=$R/challenge/autoresearch; AX=$1
RUN=$AR/wt-ts/challenge/autoresearch/coral/ts_$AX/results/tablesalt-ts-$AX/latest
W=$(ls -d $RUN/agents/* | head -1); OUT=$AR/runs/replication; mkdir -p $OUT
SP=/private/tmp/claude-501/-Users-samuelfleig-Projects-01-WORK-tablesalt/9045411f-a355-4a26-9461-d7a962e995a9/scratchpad/repl
while read -r line; do
  C=$(echo $line | python3 -c 'import json,sys;r=json.load(sys.stdin);print(r["commit"],r["eval_no"])')
  COMMIT=${C% *}; N=${C#* }; CODE=$SP/${AX}_$N; rm -rf $CODE; mkdir -p $CODE
  git -C $W archive $COMMIT | tar -x -C $CODE
  for s in 3101 3102 3103 3104; do
    $AR/shared/run_pred.sh $CODE $R/data/lab_r$s $AR/runs/preds/repl/${AX}_$N/lab_r$s
    echo "$AX eval$N $COMMIT r$s $($R/.venv/bin/python $AR/shared/paired.py --gt $R/data/lab_r$s --a $AR/runs/preds/baseline/lab_r$s --b $AR/runs/preds/repl/${AX}_$N/lab_r$s --out $OUT/${AX}_${N}_r$s.json | python3 -c 'import json,sys;r=json.load(sys.stdin);print(r["delta"],r["ci95"],r["improved"],r["worsened"])') s/t=$(grep real $AR/runs/preds/repl/${AX}_$N/lab_r$s.time | awk '{printf "%.2f", $1/96}')"
  done
  $R/.venv/bin/python $AR/shared/ood.py run $CODE $AR/runs/preds/repl/${AX}_$N/ood
  echo "$AX eval$N $COMMIT OOD $($R/.venv/bin/python $AR/shared/ood.py pair $AR/runs/preds/ood/baseline $AR/runs/preds/repl/${AX}_$N/ood --out $OUT/${AX}_${N}_ood.json | cut -c1-160)"
done < $RUN/.coral/private/ledger.jsonl
