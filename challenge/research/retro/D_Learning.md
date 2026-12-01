# Audit D — Lernen

**Autor:** Lead-Orchestrator (selbst) · **Datum:** 2026-11-22
**Quellen:** `samuelthoughts/2026-11-20-lerrai-table-ocr-speech.md`, `challenge/TRANSCRIPT.md`,
`challenge/DECISIONS.md`, `challenge/ERRORS.md`, `AGENTS.md`, `docs/{LEARNLOG,NOTES,RESULTS}.md`
(Branch `grokbot-abgabe`), `challenge/autoresearch/{LAB,PILOT_REPORT,VARIANCE_SPACE}.md`.

> **Grundregel:** Ein von einem Agenten geschriebenes Dokument ist **kein** Beleg dafür, dass
> Samuel es verstanden hat. „Nachgewiesen" verlangt eigene Worte, eigene Entscheidung oder
> eigenes Handeln mit Beleg.

---

## 1. Die stärkste Evidenz: die Selbstformulierung **vor** dem ersten Commit

`samuelthoughts/2026-11-20-lerrai-table-ocr-speech.md` (20.11.2026, vor der Implementierung):
- „Recognizing the characters is the easy part. Keeping the structure is the hard part."
- „Flatten that into a stream of text and the numbers are all still there — but the model no
  longer knows which number belongs to which label."
- Verknüpft es mit einem früheren Projekt („Algebra agent … 2D → 1D ist verlustbehaftet").
- Formuliert die **Kernfrage vorab**: „is the real bottleneck OCR quality, table structure, or
  LLM reliability?"
- Lehnt vorab ein neues OCR-Modell ab und will Messung + Validierungsschicht.

**Das ist die ganze spätere Projekthistorie in einer Seite** — inklusive des Fehlschlags
(Struktur-Ceiling 0.9365) und des Text-Walls (0.946 → 0.623). Die Frage war also nicht
nachträglich konstruiert.

## 2. Thema für Thema

| Thema | Kategorie | Beleg |
|---|---|---|
| Problemframing Struktur > OCR | **nachgewiesen** | speech-note Z. 11–21; TRANSCRIPT 00:13:05–00:13:39 |
| TEDS / TEDS-S / Cell-F1 / QA | **nachgewiesen** | `ERRORS.md` nutzt alle vier sauber; ADR-001/002/003 argumentieren mit ihnen; `score_all.py` unverändert als „Wahrheit" |
| Evaluationsdesign (MDE, Null-Experiment, Paarvergleich) | **nachgewiesen** | `PILOT_REPORT.md` (MDE 0.0013/0.0012, ungepaart 0.0045, „kleinstes vollständiges Zyklus"); `LAB.md` §5 Relevanzschwelle 0.005 |
| Data Leakage / Kontamination | **nachgewiesen** | `LAB.md` §1 „Kontamination", `events.ts` „contamination-found" — eigenständig erkannt und als zentraler Fund deklariert |
| Distribution Shift / OOD | **nachgewiesen** | `eval/real/` (ADR-017), `PILOT_REPORT.md` OOD-Ablation, Lexikon-Vorzeichenwechsel |
| Generator-Verständnis (Schriftgröße, Wortlisten, Zahlenformat) | **nachgewiesen** | `docs/NOTES.md`; `LEARNLOG.md` M0 nennt 20 px / 28 px / rechtsbündig / feste Wortlisten |
| Klassische CV / Morphologie | **ansatzweise** | `LEARNLOG.md` M2–M4 (Closing, Otsu, Projektionsprofil, Homographie, Dilatation, RANSAC) — aber das Dokument ist auf der Agenten-Branch und der Code stammt von `Claude`. Verständnis zur *Steuerung* ja, zur *Umsetzung* nicht belegt |
| TATR / multimodale Fusion | **ansatzweise** | ADR-001 ist inhaltlich stark (Ceiling 0.9365, „Struktur ist nicht unser Engpass, Text ist es"), aber der ADR-Text liegt auf `main`, die Messungen auch; Code `scripts/my_tatr_fusion.py` von Samuel. Die *Diagnose* ist nachgewiesen, die *Modellierung* nicht |
| Experimentdesign / wissenschaftliches Vorgehen | **nachgewiesen** | Null-Experiment → Ablation → Paartest → negative Antwort ohne Beschönigung (Router-Experiment) |
| Reproduzierbarkeit / Deployment | **nachgewiesen** | Containerruns, Version-/Plattformsdeltas genannt statt behauptet (`events.ts` 0.7124 vs. 0.7268), `--network none` geprüft |
| MoE / Mixture-of-Experts | **nur Exposure** | Ideeebene in `LAB.md`/`VARIANCE_SPACE.md`; kein Modell gebaut. Der „Router" war ein Decision Tree über 5 Tesseract-Varianten, nicht MoE |
| Classifier-Router / gelernte Entscheidungsbäume | **ansatzweise → negativ belegt** | Experiment war sauber und kam negativ zurück (KI enthält 0, Oracle-Decke 0.0013). Das *Durchführen* ist durch Agenten-Output belegt, nicht Samuel eigenhändig |
| Agenten-Orchestrierung | **ansatzweise** | Labor konzipiert (3 Achsen, Gate, Budget), **0 Läufe**; Abbruch dokumentiert |
| VLM / Fine-Tuning | **nur Exposure** | VLM-Board (22 Modelle) gemessen, Fine-Tune als Option im Plan, nie ausgeführt („only after a real baseline number") |

## 3. Was Samuel nachweislich **nicht** gemacht hat

- Kein eigener Commit auf `grokbot-abgabe` (alle 6 heißen „via Agent").
- Kein Fine-Tuning, kein Training, kein MoE.
- Keine Agentenläufe im Autoresearch-Labor.
- Keine Real-Data-Erhebung selbst (Skripte ja, Ausführung via Agent).

## 4. Größte Lücken + konkrete Lernziele

1. **Eigener Code vs. delegierter Code.** Das Kernpaket `tablesalt/` ist agentisch. Lernziel:
   ein Feature-Branch komplett eigenhändig (z. B. `spans.py` oder `postprocess.py` neu schreiben)
   und gegen die Baseline messen.
2. **Klassische CV von Null.** Closing/Otsu/Homographie/Dilatation sind benannt, nicht gebaut.
   Lernziel: ein einziges Modul (z. B. Perspektivkorrektur) selbst implementieren und die
   0.016-OOD-Ablation replizieren.
3. **Statistik der Messung.** MDE/Bootstrap sind korrekt eingesetzt, aber das Verständnis ist
   angewandt, nicht hergeleitet. Lernziel: das Null-Experiment und den gepaarten Bootstrap
   einmal mit der Hand nachrechnen.
4. **Generalisierung.** Der wichtigste Befund (0.99 synthetisch vs. 0.26–0.52 real) ist
   dokumentiert, aber die *Ursache* (Generator-Spezifität) ist nicht experimentell isoliert.
   Lernziel: eine Ablation, die nur eine Generator-Eigenschaft (z. B. rechtsbündige Zahlen)
   wegnimmt und misst, wie viel TEDS wegfällt.
