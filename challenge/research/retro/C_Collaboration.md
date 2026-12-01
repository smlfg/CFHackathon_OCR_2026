# Audit C — Zusammenarbeit

**Autor:** Lead-Orchestrator (selbst) · **Datum:** 2026-11-22
**Quellen:** `challenge/TRANSCRIPT.md`, `challenge/PROBLEM.md` §9, `challenge/MEASUREMENTS.md`, `AGENTS.md`, `scripts/coherence_postprocess.py`, Commit-Autoren/-Datum, `docs/LEARNLOG.md` (Branch `grokbot-abgabe`).

> **Einschränkung vorab:** Es gibt im Repo **keine** Chat-Logs, kein Task-Board und keine
> Nachrichten. Alles zu Mensch-Mensch-Dynamik stammt aus einem 14-minütigen Kick-off-Transcript
> und aus Commit-Botschaften. Wo das nicht reicht, steht hier „nicht belegbar".

---

## 1. Wer ist überhaupt im System?

| Person | Rolle laut Evidenz | Beleg |
|---|---|---|
| **Samuel Fleig** | Autor, treibende Kraft | 15 Commits + 6 „via Agent", Repo-Eigner, Site-Autor |
| **Enes** (`enescaglarr/group14-test-enes`) | **Menschlicher Teamkollege**, baute `tableparser` | `MEASUREMENTS.md` Z. 26–29; `coherence_postprocess.py` Z. 4 („Enes's tableparser output"); Commit `16cf2fc` „Team-14 polish" |
| **Mo** (S3, 20, Management & Data Science, 1. Semester) | Anwesend beim Kick-off; Rolle unbelegt | `TRANSCRIPT.md` 00:00:37 |
| **Fahad** (S5) | Co-Founder Lerrai, „owns the problem" | `TRANSCRIPT.md` Sprechermappe |
| **Elias** (S1) | Organizer/Presenter | `TRANSCRIPT.md` 00:00:02 |
| **„Ahmed"** | erwartet, nicht erschienen | `PROBLEM.md` §9.5, `TRANSCRIPT.md` 00:12:12 |
| `elmallah111-design` | Merge-Autor PR #1 | Git; Rolle unbelegt |
| **Agenten** | `Claude` (2 Commits), `Arcoy` (1), „via Agent" (6) | Git |

**Teamname:** „Team-14" bzw. `group14` (aus `16cf2fc` und `enescaglarr/group14-test-enes`).

**Erste Korrektur am Auftragstitel:** „One Human" trifft nicht zu — es gibt mindestens einen
menschlichen Kollegen mit eigenem Modell. Ob Mo und/oder Ahmed noch dazugehören, ist nicht belegbar.

## 2. Mensch ↔ Mensch

**Belegbar:**
- Enes baute einen eigenen `tableparser` (CPU + PP-OCRv5 ONNX), der 0.9704 dev / 0.9336 val96
  erreicht (`MEASUREMENTS.md` Z. 26–27). Samuel darf darauf seinen Coherence-Layer anwenden und
  meldet „4/24 improved, 0 regressed" bzw. „17/96 improved, 0 regressed" (Z. 28–29). Das ist eine
  konkrete, saubere Schnittstelle zwischen zwei Menschen.
- Samuel dokumentiert die Collaboration: `b654780` „add collapsed-header-row images and repro
  bundles for teammate", `scripts/coherence_postprocess.py` header nennt Enes namentlich.
- Kick-off: Samuel stellt die Kernfrage („ist der Engpass OCR, Struktur oder LLM?") —
  `TRANSCRIPT.md` 00:13:05–00:13:39. Das ist die Fragestellung, die das ganze Projekt trägt.

**Nicht belegbar:** Rollenaufteilung, wer welche Entscheidung traf, wie Konflikte/Überraschungen
behandelt wurden, ob die Arbeitslast gerecht war, ob Enes/Mo intellektuell Einfluss hatten.
→ **Fragen an die Kollegen:** Wer hat welchen Teil der Pipeline entworfen? Wurde Enes'
  `tableparser` je in die Abgabe übernommen oder nur gemessen? Gab es eine Diskussion, wer
  einreicht? Wie wurde „Ahmed fehlt" entschieden?

## 3. Mensch ↔ Agent

- **Kernpaket von Agenten geschrieben:** `tablesalt/` (structure, spans, ocr, postprocess,
  validate, style, types, run, selfcheck) stammt aus `cd54a0c` (Autor `Claude`) und `3c1a053`.
  Der selbstcheck-Router („second-opinion") ebenfalls.
- **Die Abgabe-Commits laufen unter „Samuel Fleig (via Agent)":** 6 von 14 Commits auf
  `grokbot-abgabe`, inkl. „16 ADRs reconstructed from history and measurements". Zwei Konsequenzen:
  1. Die ADRs sind **nachträglich rekonstruiert**, nicht in Echtzeit geschrieben — ihre
     Aussagekraft als *Entscheidungs*-Dokumente ist geringer als als *Recherche*-Dokumente.
  2. Der letzte Tag der Abgabe wurde maßgeblich von einem Agenten ausgeführt. Ob Samuel jede
     Zeile gelesen hat, ist nicht belegbar.
- **Vier-Augen-Prinzip:** Kein Beleg für ein unabhängiges Review von Agenten-Output vor dem
  Merge. `docs/LEARNLOG.md` ist eine nachträgliche Erklärung für Neueinsteiger, kein Review.
- **Stärke:** Die Delegation war gezielt und begrenzt (eine Achse, eine Datei, ein Ziel), und
  die Ergebnisse wurden gemessen, nicht vertraut.

## 4. Agent ↔ Agent

- **Ausgelegt, nie gelaufen:** `challenge/autoresearch/LAB.md` definiert 3 Achsen mit disjunkten
  Dateien (A: `preprocess.py`, B: `ocr.py`, C: `postprocess.py`), ein Budget (1.920 Bewertungen),
  einen Promotion-Gate mit gepaartem Bootstrap + Holm-Korrektur und REPL-Replikation.
- **Realität:** 0 Agentenläufe, 0 Promotions, 0 Integrationen. Abbruchbericht `PILOT_REPORT.md`
  mit dem Grund „alle LLM-Kontingente leer" — **exakt derselbe Grund, der in dieser Retrospektive
  die Subagenten stoppte.**
- **Nebenbefund:** CORAL-Isolation war technisch unzureichend (`.coral/private` lesbar, `command`
  im Binding ignoriert) → mit `sandbox-exec`-Shim behoben. Das ist echte Infrastruktur-Arbeit,
  aber für einen Lauf, der nie stattfand.

## 5. Workload (nur grob, aus Zeitstempeln)

- 20.11.: 18:20 (Challenge-Ordner) → 20:09 (VLM-Pipeline). Kick-off 11:29–~12:00.
- 21.11.: 00:09 → 19:21 kontinuierlich; Commits teils im 10–20-Minuten-Takt am Abend
  (15:28, 15:35, 15:39, 15:53, 16:40, 16:42, 16:59, 17:01, 17:10, 17:18, 17:55).
- 22.11.: 01:39 (Real-Eval).
- **Keine Stundenzahlen, keine Verteilung** auf Verstehen/Experiment/Integration/Präsentation.

## 6. Unbekannte (explizit)

1. Wer entschied, dass die CPU-Pipeline (nicht das VLM) abgegeben wird?
2. Ist Enes' `tableparser` Teil der Abgabe?
3. Gab es eine Registrierung/Rückbestätigung beim Organizer?
4. Wer ist `elmallah111-design`?
5. Wie wurden die 22 getesteten VLMs ausgewählt (ADR-004 nennt „22 VLMs") — von wem?
