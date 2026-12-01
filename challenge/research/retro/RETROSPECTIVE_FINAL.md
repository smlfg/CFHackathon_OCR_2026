# Three Days, Many Agents, One Human — What Actually Happened

**Status: FINAL** — evidence-based analysis plus owner interview (2026-11-22).  
Prepared from repository history, local artifacts, GitHub PRs, the existing documentary at
`~/Projects/01_WORK/tablesalt-doc/`, and six one-at-a-time interview answers. Nothing on the website
has been changed. This document is source material for the three existing pages, not a fourth page.

Evidence vocabulary: **[F]** verified fact with a source; **[I]** interpretation; **[U]** unknown or
insufficient evidence; **[INT]** owner statement from the interview, not independently verifiable.
Confidence is stated where it is not high.

> **Method limitation.** Four independent audits were commissioned (engineering process,
> technical/scientific evidence, collaboration, learning evidence). All four attempts were blocked
> by provider quotas (OpenCode Go weekly limit, MiniMax Token Plan limit, free-tier limit), so the
> synthesis was performed by the lead agent alone against the same sources. **There is no
> independent replication of these readings.** PR numbers are self-reported by their authors unless
> a committed artifact corroborates them; an agent's report is never treated as proof that an
> experiment succeeded.

---

## I. Executive Assessment

The hackathon produced two different results that must not be collapsed into one.

**What succeeded.** A reproducible evaluation apparatus was built before modelling: the organizer's
scorers were never modified, every run was logged with tier breakdown and provenance, and a
23-model VLM board gave the team a real comparison instead of a reputation contest **[F:
`score_all.py` unchanged since `052a638`; `benchmarks/dev/LEADERBOARD.md`; commits `7e0d32b`,
`c4422f2`]**. The shipped submission is a CPU-only classic-CV + Tesseract pipeline at dev **0.9971**,
never-seen fresh96 **0.9931**, verified offline in a 520 MB container **[F: PR #2 body, 2026-11-22
00:26Z, branch `grokbot-abgabe`; PR #2 README]**. Just as notably, the team measured that same
submission on five real public datasets and reported **0.26–0.52 TEDS** against its own 0.99 target
**[F: ADR-017 in PR #2; `eval/real/reports/summary.json`]**.

**What failed.** Not the score: the measurement programme found the limits of its own instruments.
The oracle experiment killed the TATR-as-replacement hypothesis (structure ceiling 0.9365 below the
VLM's 0.9612 end-to-end) **[F: ADR-001]**; the learned router's best held-out gain was +0.00032 with
a 95% CI including zero **[F: `tree_adapter_report.json`, cited in `tablesalt-doc/research/
PROVENANCE.md` §2.8]**; the autoresearch lab produced **zero agent runs, zero promotions, zero
integrations** after budgets ran out **[F: `challenge/autoresearch/PILOT_REPORT.md` lines 3, 27–28]**.
The deeper limitation is conceptual: nearly all synthetic gains rest on generator knowledge (font,
alignment, fixed word lists, one number format), and the lexicon that helped on synthetic data
**reversed sign** on real documents **[F: `PILOT_REPORT.md` lines 11, 20]**. The reported hidden-set
drop (TEDS 0.882 / QA 0.759) originates in a Gemini session and was never reproduced here **[F/U:
`PILOT_REPORT.md` line 20; `PROVENANCE.md` §2.5]**.

**What matters most.** The team learned to label *measured*, *reported*, and *hypothesis* before it
learned to generalise. That is a real engineering gain, and in the interview Samuel named exactly
this — honest documentation of the gaps — as what he is proudest of independently of the score
**[INT]**. The central unresolved question is whether 0.9971 on synthetic tables transfers to
Lerrai's actual tax documents; the repo now contains evidence that it probably does not **[I, high]**.

**Outcome status:** PR #2 was still an **open draft, not merged**, at the last documented state
(`gh pr view 2`, updated 2026-11-22T00:39Z; local HEAD `0ea8b01`, origin/main `973cc2d`). No
organizer evaluation result is documented in the repository or PRs **[U]**. "We won" and "we lost"
are both unsupported; "we shipped a verified, generator-specialised submission and said so" is
supported.

---

## II. How I Worked

**Problem framing was strong and early.** Before implementation Samuel wrote, in his own voice,
that this is not an OCR problem but a structure problem, that 2D→1D is lossy, and that the decisive
question is whether the bottleneck is OCR quality, table structure, or LLM reliability **[F:
`samuelthoughts/2026-11-20-lerrai-table-ocr-speech.md` lines 11–21, 29–35]**. In the interview he
located his genuine understanding in **architecture trade-offs** — why TATR, the VLM, and classic CV
each won or lost at a given moment **[INT]**. Those two records agree: the framing and the ADRs are
his written reasoning, while much of the low-level measurement apparatus was produced with agents.
The research question shifted from "which bottleneck?" to "how do we raise QA?" to "does this
generalise?", but the shifts were driven by results **[I, medium-high]**.

**Three habits that helped, with consequences:**

1. **Fix the ruler first.** The official scorers were never modified; runs carry per-tier TEDS, QA,
   CellF1, timings, and commit/prompt provenance **[F: `score_all.py`; `metrics/runs.jsonl`;
   `pipeline/store.py`]**. Consequence: the team could reject its own favourite ideas with numbers.
2. **Write the failure taxonomy before the fix.** Seven named error classes with costs and table
   ids **[F: `challenge/ERRORS.md` lines 8–16]**, later narrowed to four collapsed-header repro
   bundles **[F: `challenge/collapsed_header_cases/`]**. Consequence: fixes were targeted and
   testable.
3. **Accept negative results publicly.** TATR replacement, T3 preprocessing, the router, and the
   lexicon OOD effect were all measured and reported as losses **[F: MEASUREMENTS lines 11–18;
   ADR-001; `PILOT_REPORT.md` lines 11–16; ADR-017]**, and the owner's pride in "honest documentation
   of the gaps" confirms this as a deliberate value, not an accident **[INT]**.

**Three habits that constrained progress, with consequences:**

1. **The "one task" contract did not match where the energy was.** At 11:47 on 21 Nov,
   `NEXT_STEP.md` was accepted via HAI with exactly one task — raise QA via `collapsed-header-row`
   — and explicit builder/verifier/researcher roles **[F: `Projek-Managment/NEXT_STEP.md` lines
   3–26, 29–32]**. The same afternoon brought a CUDA benchmark, TATR fusion, a small-model matrix,
   teammate pipelines, Layer-1 coherence, PR #1's router, and the CORAL lab **[F: commits
   `7305ffa`, `3cbde1b`, `f505b61`, `3c1a053`; `LAB.md`]**. In the interview, the period he felt
   *most* productive was building the VLM/TATR track — precisely the track the focus document did
   not cover **[INT]**. Consequence: the gate named a symptom while the real work was an architecture
   decision; parallelisation produced knowledge but weakened ownership **[I, high]**.
2. **Adaptive use of the yardsticks.** `postprocess.py` was developed against all 120 dev+val96
   tables and checked with "0/120 GT harmed" **[F: `LAB.md` line 32]**. Consequence: the lab had to
   rebuild a DEV/PROMO/REPL ladder later **[F: `LAB.md` §2]**. A 2-pixel render change moved dev
   FINAL from 0.6608 to 0.6989 — larger than the planned relevance threshold **[F: `LAB.md` lines
   137–140]**.
3. **Delegation outran verification.** The winning pipeline arrived as one 2,827-line commit by
   Arcoy with `Co-Authored-By: Claude Opus 5.5` **[F: `cd54a0c`]**; PR #1 was generated by Claude
   Code **[F: PR #1 body]**; the 17 ADRs in PR #2 were reconstructed after the fact by an agent
   **[F: PR #2 body]**. In the interview, the point where he felt he lost control was the
   autoresearch lab **[INT]** — the one system designed to make agents autonomous. Consequence:
   where the repo shows no personal validation trail, authorship remains ambiguous **[U]**.

**Time management:** the evidence supports phase boundaries (framing/board on day 1, parallel tracks
and ship decision on day 2, clean-up and external evaluation on day 3), but **no reliable percentage
split** of effort between understanding, experimentation, integration, and presentation **[U]**.

**Handling setbacks.** When results contradicted expectations, the recorded behaviour was to record
the contradiction, not suppress it: the oracle killed TATR, the null experiment calibrated the noise
floor (paired MDE 0.0013 at n=96), the router's CI straddled zero, the lexicon flipped OOD, and the
lab was aborted by owner instruction when budgets were gone **[F: ADR-001; `PILOT_REPORT.md` lines
9–16]**. The hidden drop was labelled *reported*, not measured **[F]**.

---

## III. How the Project Evolved

**Nov 20 — framing and breadth.** Repo initialised 11:29, organizer kit 11:42 **[F: `fe0ae9d`,
`052a638`]**. By evening: a 22-model VLM board, an offline gallery, challenge notes, TATR research,
and postprocess P0–P5 taking MinerU from 0.9659 to 0.9862 on dev **[F: `7e0d32b`, `a0b9c1c`,
`8504ca8`; MEASUREMENTS lines 13–18]**.

**Nov 21 — the decisive reversal.** The CUDA harness reproduced TATR→Tesseract exactly and showed
Tesseract consuming 89.4% of wall time, so a GPU would not help that architecture **[F:
MEASUREMENTS lines 19–21; ADR-003]**. At 17:10 Arcoy's classic-CV pipeline was committed; at 18:21
PR #1 (Claude-generated self-check router) was merged by `elmallah111-design`. ADR-005 records the
ship decision: classic CV + Tesseract (dev 0.9971, val200 0.9963, 520 MB, no weights) over the VLM
(0.9862, 3.56 GB image), TATR fusion (0.7268), and teammate Enes's `tableparser` + coherence
(0.9774 dev, not built) **[F: ADR-005 in PR #2; MEASUREMENTS lines 26–29]**. The VLM branch remained
the richest source of *understanding*; the classic-CV branch became the *submission* — and the owner
identifies building the former as his most productive time **[INT]**.

**Nov 21 late — instruments, not models.** The lab found contamination, the render gap, a calibrated
noise floor, a router with no reliable gain, and an OOD lexicon sign flip, then aborted with zero
agent runs **[F: `LAB.md` §§1, 7, 8b; `PILOT_REPORT.md`]**. The reported hidden drop fits that
picture but is not reproduced locally **[F/U]**.

**Nov 22 — hand-in.** Six commits authored "Samuel Fleig (via Agent)" added 17 ADRs, PDF input, a
permissions fix, lint/tests, and the real-data evaluation: 2,767 insertions across 56 files, with
no prediction changed **[F: PR #2; `gh pr diff 2 --name-only`]**. The same PR states the 0.99-real
target is unmet (0 of 4 text-GT sets) **[F: ADR-017]**.

**Four kinds of success, kept separate:**

| Category | Assessment |
|---|---|
| Hackathon outcome | Strong verified synthetic score and container; final official result and PR merge status unknown **[F/U]** |
| Technical capability | High: multi-architecture harness, scorer integration, offline container, edge cases, tests **[F]** |
| Scientific understanding | High on measurement validity, error taxonomy, OOD limits; decisive negative results **[F]** |
| Reusable assets | Real but uneven: leaderboard, store, ADRs, LEARNLOG, `eval/real/`, lab design; much tied to generator assumptions, some artifacts untracked **[F]** |

**Was the final submission the strongest working solution?** On the benchmark, yes: 0.9971 beats
every measured alternative **[F]**. As a general table extractor, no — and the repo says so itself
(0.26–0.52 on real data) **[F]**. It was the strongest solution **for the stated synthetic
objective**, not for the problem the organizer sells **[I, high]**.

---

## IV. How We Worked Together

**Human–human teamwork.** The transcript describes two groups of three **[F: `TRANSCRIPT.md`
00:00:52]**. Git shows non-organizer human authors Samuel (15 commits), Arcoy (one large commit that
became the submission), `elmallah111-design` (merge of PR #1), and Enes, whose `tableparser` exists
as artifacts under `out/enes_repo/` with a detailed `NIGHT_LOG.md`, but who has **no commit in this
repository** **[F: `git log --all`; `out/enes_repo/NIGHT_LOG.md`]**. In the interview Samuel confirmed
the human team existed but that **parallel work rarely met** **[INT]** — integration happened through
commits and PRs late in the process, matching the artifact record **[F]**. Responsibilities were
never formally recorded; the evidence supports "Arcoy's pipeline integrated and shipped; Enes's
measured and consciously declined; Samuel owning measurement, documentation and the focus contract"
 **[I, medium]**. Workload balance and disagreements remain unknown **[U]**.

**Human–agent collaboration.** Agents wrote code committed under human names or `via Agent`
trailers; Samuel appears to have set numeric targets, run scorers, and documented results **[F:
MEASUREMENTS rows; `NEXT_STEP.md`; PR bodies]**. Where he personally validated an agent's output,
the repo shows it (the CUDA harness reproducing 0.7268 exactly) **[F: MEASUREMENTS line 20]**. Where
it does not, authorship stays ambiguous **[U]**.

**Agent–agent orchestration.** The CORAL lab was designed with three axes (preprocess / OCR /
postprocess), hidden GT, a scorer-budgeted grader, promotion gates, bootstrap and Holm corrections,
and replication sets **[F: `LAB.md` §§2–5]**. It was technically thought through and then never ran:
all three agent-state files show zero scorer calls, and the pilot is an abort report **[F:
`PILOT_REPORT.md` lines 3, 27–28; `PROVENANCE.md` §2.11]**. The interview sharpens this: the lab is
where he felt control was lost **[INT]**. Designing an orchestration system and running one are
different activities; only the first happened.

**The flywheel he says was missing.** His regret was not "fewer agents" or "one more model" — it was
**not having a real ML flywheel** **[INT]**. In his own framework, a loop is a flywheel only if there
is an independent truth to measure against, exactly one thing varied, a pre-stated falsification
condition, a stopping rule, and knowledge that stays valid after the next change; otherwise it is a
"death flywheel" where the next explanation only gets more expensive **[INT]**. Applied to TableSalt:
the lab specified most of these on paper (fresh sets, paired MDE, promotion gate, replication) but
executed none of them **[F]**; meanwhile the generator corpus could act as a *false* truth — the
lexicon improved synthetic scores and hurt OOD, and real documents scored 0.26–0.52 **[F]**. A loop
can run perfectly and still optimise the wrong reality **[I, high]**. The 40 px/90 px crop example in
his answer is explicitly borrowed from another project and is **not** used as TableSalt evidence
**[INT]**.

**Questions still worth asking teammates:** who felt owner of the ship decision; how work was
divided on the day Arcoy's pipeline arrived; whether Enes's pipeline was discussed as a team; and
whether the parallel tracks felt like helpful coverage or like duplicated effort. No motivations are
inferred here.

---

## V. What I Learned — and What Comes Next

**Demonstrated understanding** (evidence of explaining, deciding, or diagnosing personally):

- Structure > text as the core problem, and 2D→1D as the lossy step **[F: own talk note, lines 11–21]**.
- Architecture trade-offs — confirmed in the interview as the area of genuine understanding **[INT]**,
  and visible in ADR-001 (oracle kills TATR), ADR-003 (OCR, not TATR, is the speed lever), and the
  ship decision ADR-005 **[F]**.
- Metric design: why tier weights, QA, CellF1, and noise calibration matter **[F: `NEXT_STEP.md`
  lines 7–14; `LAB.md` §7; MEASUREMENTS method notes]**.
- Error taxonomy and diagnosis with concrete table ids **[F: `ERRORS.md` lines 8–16, 36–40]**.
- Measurement validity: render gap, contamination, paired-vs-unpaired MDE **[F: `LAB.md` lines
  32, 137–140; `PILOT_REPORT.md` line 10]**.
- Generalisation reasoning: lexicon sign flip, OOD ablation, honest real-data gap **[F:
  `PILOT_REPORT.md` lines 11, 20; ADR-017]**.
- Knowing what a flywheel requires — stated as a personal standard in the interview **[INT]**, even
  though the lab was never executed **[F]**.

**Emerging understanding** (engaged and decided, but independent mastery not established):

- MoE / classifier routing: the oracle ceiling over five variants of *one* pipeline says nothing
  about routing between TATR / VLM / classic CV **[F: `PROVENANCE.md` §2.8; ADR-015 proposed, not built]**.
- Agent orchestration and gating: well specified, never executed; the owner's own loss-of-control
  answer points here **[F/INT]**.
- Deployment verification: container, PDF input, edge cases — mostly agent-performed, with a
  documented result but limited evidence of personal debugging **[F/U: PR #2]**.

**Exposure only** (present in the repo, no evidence of independent comprehension):

- Internal mechanics of TATR/DETR and multimodal fusion, homography implementation details, CUDA
  image internals, ruff/test infrastructure, the 17 reconstructed ADRs as *personal* reasoning
  **[F/U: agent-authored commits and PR #2 body]**.

**Five major takeaways**

1. A fixed ruler plus an append-only ledger is a bigger advantage than a clever model — it is what
   made the negative results trustworthy **[F]**.
2. Near-perfect synthetic scores can be generator knowledge; the lexicon sign flip and real-data
   gap are the decisive evidence **[F]**.
3. An oracle experiment is the cheapest way to kill a wrong architecture before it eats a day
   **[F]** — architecture trade-offs are where the owner says his understanding is real **[INT]**.
4. Parallel work produced the shipped artifact from a different branch than the lead's own track:
   the team worked, but the tracks rarely met **[F/INT]**.
5. A designed-but-unrun agent system still produced useful knowledge; what was missing was a real
   flywheel with an independent truth — and the honest reporting of that gap is itself a durable
   achievement the owner claims for himself **[F/INT]**.

**Three working practices worth keeping:** fixed official scorer + append-only measurements; error
classes with ids and costs before fixes; explicit measured / reported / hypothesis labels.

**Three changes for the next hackathon:** (1) keep one clean holdout and never adapt on it, even
when it is small; (2) before every loop, write the one varied thing, the falsification condition and
the stopping rule — the owner's own five checks **[INT]**; (3) make the architecture decision on
real-data evidence before 24 hours are gone, not at hand-in.

**One central unresolved question:** *Which part of the 0.9971 synthetic score survives on real tax
documents with exact text ground truth, and can a general structure model close the 0.47–0.73 TEDS
gap without losing the container and latency budget?* **[U; ADR-017 gives the gap, not the answer]**

---

## Interview record (six answers, paraphrased)

| Topic | Answer |
|---|---|
| Most productive | Building the VLM/TATR track |
| Loss of control | The autoresearch lab |
| Human team | Yes, but parallel work rarely met |
| Regret | Not having a real ML flywheel |
| Real understanding | Architecture trade-offs |
| Pride independent of score | Honest documentation of the gaps |

## Remaining unknowns (not resolved by the interview)

1. Administrative final state: PR merge, collaborator invite, team registration, organizer feedback.
2. Human workload balance, disagreements about the ship decision, and teammates' view of the parallel tracks.
3. Whether the 17 agent-reconstructed ADRs were personally checked line by line.
4. Any precise split of time between understanding, experimentation, integration and presentation.

## Suggested insertions into the existing website (not applied)

These point at existing IDs in `tablesalt-doc/site/src/content/events.ts`; no website file was edited.

- **Tech timeline** (`ch-open`, between `ev-2026-11-21-coherence-layer` and
  `ev-2026-11-21-submission-container`): "Four candidates, one container slot" — ADR-005 comparison
  (0.9971 / 0.9862 / 0.7268 / 0.9774), status `documented` with `measured-official` numbers. Do not
  present the VLM track as a failed submission; it was the scientific comparison set.
- **Tech timeline** (new day-3 event after `ev-2026-11-21-submission-container`): "ADR-017: the
  0.99 target tested on real tables" — 0.26–0.52 TEDS vs 0.9971 synthetic, `measured-local`, with
  the sampling caveat (first acceptable tables, not random).
- **Learnings timeline** (attach to `ev-2026-11-21-hidden-drop`): the hidden number is `reported`;
  the lexicon sign flip is the only measured mechanism offered for it — do not upgrade its status.
- **Learnings timeline** (new event in `ch-instruments` or `ch-open`): "A flywheel, not a loop" —
  the owner's five checks (independent truth, one varied thing, falsification condition, stop rule,
  validity after change) as a standard; note that the lab designed these but never ran them. Source:
  this interview. Do **not** include the borrowed 40 px/90 px crop numbers as TableSalt evidence.
- **Learnings timeline** (new event): "One task, many tracks" — accepted `NEXT_STEP.md` 11:47 vs the
  afternoon's five new tracks; frame as an ownership question, not a verdict on curiosity.
- **Story timeline** (21 Nov evening): "The submission came from another branch" — the merged
  pipeline was Arcoy + Claude's classic-CV track; Samuel's VLM/TATR work produced the evidence that
  justified the choice, and was where he felt most productive. Keep role-based speaker attributions
  per `PROVENANCE.md` §2.12.
- **Story timeline** (day 3): "Honest hand-in" — PR #2 states the real-data gap while shipping the
  synthetic winner; mark merge status and organizer feedback as unknown until confirmed.
