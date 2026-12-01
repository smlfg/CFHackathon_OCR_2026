# Lead annex — independent evidence for the retrospective

**Status:** non-destructive annex. `challenge/RETROSPECTIVE.md` was overwritten by a parallel
session with a final draft (including eight interview answers) while this line of work was running.
This file preserves the evidence from the OpenCode/HAI line so it can be merged or rejected
explicitly. Nothing in the main document was edited.

Evidence cut: 2026-11-22 ~11:00 CET. Mission `M-20261122T105055-8b422e7a`, lease
`S-20261122T105101-206fbe41`. Labels: **[V]** file/commit/scorer, **[I]** interpretation, **[U]** unknown.

## 1. Independent workers actually used in this line

- **Worker A — Engineering Process** completed via `opencode/longcat-2.5-free` (read-only).
- **Worker D — Learning** completed via `minimax-coding-plan/MiniMax-M3.1-Flash` (read-only).
- Workers B and C failed three times: OpenCode Go weekly limit → Token Plan limit → Free usage
  limit. Technical and collaboration dimensions here are lead analyses, not independent audits.
  (Note: the main document's Appendix D says no model-selection tool was exposed; in this session
  `tools.opencode.models` did expose exact model IDs, so the reruns above were possible.)

## 2. External real-data evaluation — the late correction [V]

Commit `fdf8c8f` (2026-11-22 01:39 CET) on `origin/grokbot-abgabe` / `origin/pr/2`, authored
**"Samuel Fleig (via Agent)"**, adds ADR-017 and `eval/real/`. The submission pipeline scored on
five real public datasets (main @ `973cc2d`, CPU Tesseract, n≈30/set):

| Dataset | TEDS | TEDS-S | Cell-F1 |
|---|---:|---:|---:|
| SciTSR-PD | 0.5166 | 0.6529 | 0.1756 |
| FinTabNet | 0.4703 | 0.5801 | 0.1343 |
| ICDAR-2013.c | 0.3192 | 0.4493 | 0.0737 |
| PubTabNet | 0.2590 | 0.4548 | 0.0675 |
| cTDaR (text GT absent) | – | 0.2458 | – |

Samuel's second success criterion, **≥ 0.99 mean TEDS on five real datasets**, is explicitly open
(0 of 4 text-GT sets reach it). ADR-017 attributes the gap to generator-specific assumptions
(font size, right-aligned numbers, lexicon snap, single number format), structure failing first
(TEDS-S 0.45–0.65) and text next (Cell-F1 0.07–0.18). Sampling: first acceptable tables, not random.
cTDaR data/code excluded for unclear licence; only its score row is committed.

**[I]** The main document's section III ends at 22 Nov with "no new measurement row" and does not
contain ADR-017. This is a material omission: the strongest scientific correction to the 0.98
synthetic claim happened in an agent-authored branch after the competition narrative was written.

## 3. Classic extractors measured on 21/22 Nov [V]

Scored with the official scorer on `data/dev` (24 tables). Rows appended to
`challenge/MEASUREMENTS.md`; board regenerated from 23/22 to **28 rows** in `metrics/LEADERBOARD.md`.

| Tool | FINAL | T0/T1/T2/T3 | QA | s/table |
|---|---:|---|---:|---:|
| Docling 2.151 toolkit (layout + TableFormer + RapidOCR) | 0.8132 | 0.770/0.975/0.896/0.705 | 0.758 | 2.38 |
| TATR + Tesseract (older, now on the board) | 0.6608 | 0.831/0.877/0.738/0.623 | 0.275 | – |
| PP-Structure (PaddleOCR 3.7, stock) | 0.6083 | 0.857/0.800/0.799/0.432 | 0.325 | 6.52 |
| img2table (CV + Tesseract per cell) | 0.5868 | 0.807/0.759/0.638/0.501 | 0.375 | 4.42 |
| Camelot 2.0 (PDF + OCRmyPDF layer) | 0.2296 | 0.730/0.279/0.120/0.175 | 0.200 | 0.95 |

**Correction [V]:** `pred_paddle` (0.9570) is byte-identical to `predictions/paddleocr-vl`
(24/24 files, aggregate md5 `c0a421c4f290`) and came from `vlm_to_html.py --raw raw/paddle`.
It is the VLM, **not** PP-Structure. Evidence: `predictions/pred_paddle/SOURCE.md`.
Camelot required a lossless img2pdf page + OCRmyPDF text layer; with Pillow's JPEG-in-PDF it
recognised a 13×4 grid as 3×3 — a measurement-method finding, not a model result.

## 4. Worker A — process findings (independent) [V]

- Problem framed before own code: transcript/problem/plan files 20 Nov 18:13–18:16; first own build
  commit `7e0d32b` 20 Nov 20:09. [V] commits + mtimes, confidence high (mtimes movable).
- Four worktrees, six branches. `feat/vlm-ocr-bench` tip `0ea8b01` is **not** an ancestor of `main`,
  `origin/main` or `fdf8c8f`; `merge-base 0ea8b01 origin/main` = `7e0d32b`. [V] git ancestry.
- PR #2 (`grokbot-abgabe`) still **OPEN**; all eight handoff boxes in `AGENTS.md:100-108` unchecked;
  local `main` = `cd54a0c`, `origin/main` = `973cc2d`. [V] `gh pr list`, git state.
- ADRs mostly retroactive: 0 real ADRs at `8504ca8`, 1 at `7305ffa`, 3 at `76a98f6`,
  **16 reconstructed in one agent commit `e8892f6` (22 Nov 01:25)**, 17 at `fdf8c8f`. [V]
- `postprocess.py` was developed against **all 120 tables, no holdout** (`LAB.md:32`); a 2 px render
  gap moves FINAL 0.6608 → 0.6989 (`LAB.md:137-140`). Noise floor was measured (paired MDE
  0.0012–0.0013), so the instrument was known — the sets were still adaptive. [V]
- No stored `selftest_workflow.py` log and no pytest artifact found; `challenge/autoresearch/` is
  untracked (lab evidence not reproducible from git). [V]

## 5. Worker D — learning classification (independent) [V/I]

**Demonstrated (own voice, high confidence):** OCR vs structure ("2D → 1D is lossy"), evaluation and
experiment design (two pipelines on identical tables, ADRs), reuse over training.
**Emerging (owner decisions, no independent explanation):** TATR, TEDS/QA/CellF1 detail, leakage,
deployment. **Exposure only (no evidence of own understanding):** classic CV/morphology internals,
VLM internals, MoE/routers, distribution shift, synthetic-vs-real.
Worker D's caveat: repo documents are committed by Samuel but may be agent-authored, so "authored"
≠ "demonstrated understanding". Specific denoise/NMS decision is credited to the owner in the main
document's interview record; that is a narrower claim than general VLM mastery.

## 6. What this annex would change in the main document

1. Section III needs a 22 Nov entry for ADR-017 / `eval/real/` and the open 0.99 real-data target.
2. Section I needs the branch-integration fact (best line never merged, PR #2 open) — it is partly
   there ("checklist unchecked"), but not the ancestry evidence or PR state.
3. Section II needs the retroactive-ADR and no-holdout findings as process limits.
4. The four classic-tool rows and the `pred_paddle` correction should be noted so the 28-row board
   is not misread as 23 untouched VLM rows.
5. Appendix D should reflect that model selection *was* available here and that HAI granted a lease
   (`authenticated_owner: false` applied to a different session/state).

**Recommendation:** merge items 1–4 into the final document; keep Appendix A (interview) and the
owner's eight answers untouched. Ask the owner before changing the website.
