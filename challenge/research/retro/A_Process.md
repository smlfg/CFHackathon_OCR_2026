# Audit A — Engineering-Prozess

**Autor:** Lead-Orchestrator (selbst, keine Subagenten — Kontingentlimit) · **Datum:** 2026-11-22
**Quellen:** Git-Historie aller Branches, `challenge/PLAN.md`, `challenge/DECISIONS.md`, `docs/RESULTS.md` (Branch `grokbot-abgabe`), `AGENTS.md`, `submission_template/`, `eval/real/`.

---

## 1. Git-Historie in Zahlen

| Branch | Commits | HEAD | Inhalt |
|---|---:|---|---|
| `feat/vlm-ocr-bench` (lokaler HEAD) | 17 | `0ea8b01` | CUDA-TATR-Submission + P0..P5 |
| `origin/main` | 7 | `973cc2d` | Merge PR #1 (`feat/selfcheck-router`) |
| `origin/grokbot-abgabe` | 14 | `fdf8c8f` | main + 6: lint, PDF-Input, ADRs, real-eval |
| `lab/autoresearch-a` | 6 | `c4422f2` | Labor-Autoresearch (abgebrochen) |
| `lab/autoresearch-ts` | 6 | `cd54a0c` | zweite Laborlinie |
| `feat/research-observatory` | 5 | `7e0d32b` | ältere Kopie (Worktree `tablesalt-observatory`) |
| `feat/tatr-polish`, `tesseract-pipeline`, `pr/1`, `pr/2` | 0–1 | | Zwischenzustände |

**Autoren:** `Samuel Fleig` 15, `Claude` 2, `Arcoy` 1, Organizer (`metinferhat`/`Ferhat Metin`) 2,
`elmallah111-design` 1. Auf `grokbot-abgabe` steht der Absender teils als
`Samuel Fleig (via Agent)`.

**Worktrees:** 4 (`tablesalt`, `tablesalt-observatory`, `autoresearch/wt`, `autoresearch/wt-ts`).
→ **Konsequenz:** parallele Linien, von denen zwei nie integriert sind.

## 2. Plan vs. Realität

`challenge/PLAN.md` (M0–M5) ist sauber geschrieben und weitgehend eingehalten: M0 (Floor), M1
(Fehlerklassen), M2 (`val` als Entscheidungsset), M3 (Kandidatentabelle), M4 (Container), M5
(Doku). Abweichungen:

- **M3-Kandidat 1 gewinnt, nicht 3/4/5.** Geplant waren TATR (3), VLM (4), Fine-Tune (5).
  Eingereicht wurde die verbesserte Tesseract-/KV-Pipeline (1). Die VLM-Linie (MinerU2.5)
  endet bei 0.9862, ist aber **nicht** im Container lauffähig.
- **M4:** Der Container wurde gebaut und offline geprüft (520 MB, `--network none`, 4 s/24 Tabellen,
  dev 0.9971). Belegt in `README.md` von `grokbot-abgabe` und `42f569f`.
- **M5:** erfüllt überdurchschnittlich (ADR, MEASUREMENTS, RESULTS, LEARNLOG, ERRORS, eval/real).

## 3. Reproduzierbarkeit

- `docs/RESULTS.md` (Branch `grokbot-abgabe`): eine Zeile pro Lauf, nie editiert, inkl. `s/table`
  und `Fallbacks`. 0.348 → 0.9748 → 0.9971.
- `challenge/MEASUREMENTS.md`: chronologisch, inkl. Containervarianten und Fehlerkorrekturen
  (z. B. `1.234` vs. `1234`, `29c7d75`).
- `tools/eval_local.py` als Ein-Befehl-Messweg.
- **Korrektur-Commit `29c7d75`** zeigt: der Selbsttest-String wurde so gewählt, dass die
  Zahlformat-Klasse sichtbar wird — Messen am eigenen Lineal wurde korrigiert.

## 4. Integration und Deployment

- Abgabe-Artefakt = `tablesalt/` (CPU, keine Gewichte, 520 MB) — **nicht** der CUDA-TATR-Container
  (3.56 GB) und **nicht** das MLX-VLM.
- **ABGLEICH AGENTS.md §6:** Punkt 1 „Branch ist in main" ist **offen** — `origin/main` steht auf
  `973cc2d`, die Abgabe liegt auf `grokbot-abgabe` (+6). Punkte 2–5 sind auf `grokbot-abgabe`
  erfüllt (Build, `--network none`, Score-Reproduktion 0.9971, Edge-Cases inkl. PDF-Input
  `f595341`). Punkt 7 (s/table im Container) erfüllt (1.1–1.4 s/Tabelle, `eval/real`).
- **Unbekannt:** Punkt 8 (Registrierung + Rückbestätigung) ist im Repo **nicht dokumentiert**.

## 5. Prozess-Stärken (belegt)

1. **Messregel vor dem Bauen** — „every step produces a number" (`PLAN.md`), Null-Experiment vor
   dem ersten Δ (`PILOT_REPORT.md`), MDE 0.0013 als Schwelle.
2. **Korrektur statt Vertuschung** — Render-Lücke 0.038, Winner's Curse 0.044, Kontamination
   selbst gemeldet (`LAB.md` §1).
3. **Deployment als Teil der Zahl** — Containerrun 0.7124/0.9971, Version- und Plattformdelta
   0.014 named instead of assumed.

## 6. Prozess-Schwächen (belegt)

1. **Zwei konkurrierende Linien ohne frühzeitige Entscheidung.** VLM (MLX, host-only) und
   KV-Pipeline (CPU, containerfähig) liefen parallel; die Einreichung nutzt die CPU-Linie.
   Kein ADR, der die Wahl *vor* dem Aufwand begründet — ADR-017 begründet sie nachträglich.
2. **Viele Branches/Worktrees, wenig Integration.** 7 Branches, 4 Worktrees, 2 Laborlinien mit
   0 integrierten Ergebnissen.
3. **Automatisierung vor Messweg.** Das Autoresearch-Labor wurde gebaut, bevor ein lokaler
   Messpfad existierte; der Lauf brannte das Budget und wurde abgebrochen (`PILOT_REPORT.md`).
4. **Agenten-Output ohne Vier-Augen.** `tablesalt/` (Kernpaket) stammt aus einem einzigen
   Agenten-Commit (`cd54a0c`, `Claude`); `polish/` nur auf `feat/tatr-polish`. Kein Beleg für
   ein unabhängiges Review vor dem Merge.

## 7. Was ich nicht beantworten konnte

- Ob `grokbot-abgabe` jemals eingereicht/registriert wurde.
- Ob der CUDA-Container (`feat/vlm-ocr-bench`) je als Abgabe gedacht war oder ob das die
  Nebenlinie ist.
- Zeitanteile (Verstehen vs. Experiment vs. Integration) — Commits haben nur Tagesstempel,
  keine Stundenzahl pro Aktivität.
