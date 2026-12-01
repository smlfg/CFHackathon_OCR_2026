# TableSalt line A — lab brief. MEASURE, DON'T TALK.

Pipeline: classical CV + Tesseract, table image -> JSON cells. Contract: `python predict.py <images> <out>`.
Python: `/Users/samuelfleig/Projects/01_WORK/tablesalt/.venv-lab/bin/python` (cv2, numpy, pytesseract, rapidfuzz).

    tablesalt/preprocess.py  illumination, binarisation, deskew, perspective
    tablesalt/structure.py   rules, blobs, rows, columns          tablesalt/spans.py  headers, spans, dashes
    tablesalt/ocr.py         Tesseract crops + read variants       tablesalt/postprocess.py  formats, minus, lexicon, choose_reads
    tablesalt/config.py      all thresholds

## The loop (this is the whole job)
1. Pick ONE concrete error from `sample/error_registry.jsonl` (or from the last quick_eval output).
2. Patch ONE thing (one rule, one threshold, one function). Small diff.
3. `python quick_eval.py`  (~30-45 s, FREE, unlimited): paired dFINAL vs baseline on the 96 open tables
   + every changed cell marked FIXED / BROKE / still-wrong.
4. dFINAL > 0 and no BROKE -> keep. Otherwise revert (`git checkout -- <file>`) and try the next idea.
5. Repeat. Aim for 10+ local iterations before your first `coral eval`.

Use `coral eval` (hidden 96 tables, paired vs baseline, BUDGET 4 TOTAL) only for a change that is
already positive locally. The hidden result is the truth; the open sample can be overfitted.

## Facts (measured)
- Baseline FINAL ~0.994-0.998. Residual errors: almost all T3, one wrong digit in a number
  (`1`->`4` x12, dropped leading digit x4, `5`->`9`, lost minus, lost unit). Structure ~0.999.
- Ablations (paired, 4 seeds): lexicon snapping is worth +0.032, perspective +0.016,
  3-read digit vote +0.0012, median filter +0.0009.
- Smallest real effect detectable on hidden: ~0.0013. Anything below is noise.
- Generalisation matters: a rule that only fits this generator's vocabulary may hurt real tables.

## Rules
- Only your axis' files (task description). No new dependencies, no network.
- <= 2 s per table per worker.
- NOTES.md: ONE line per experiment: `idea | file | local dFINAL | FIXED/BROKE | kept?`. No essays.
- `coral eval -m` message: one sentence hypothesis + error class.
- Do not read outside your workspace (sandboxed anyway).
