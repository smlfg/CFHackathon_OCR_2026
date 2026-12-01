# Three Days, Many Agents, One Human — What Actually Happened

**Retrospektive · TableSalt / lerrai OCR-Hackathon, GRAVITY Heilbronn, 20.–22.11.2026**
**Stand:** vorläufig (Evidenz aus Repo, Git und Doku; **Interview mit Samuel ausstehend**)
**Belege:** [`A_Process.md`](A_Process.md) · [`B_Science.md`](B_Science.md) · [`C_Collaboration.md`](C_Collaboration.md) · [`D_Learning.md`](D_Learning.md)

> **Quellen-Disziplin:** Fakt = Datei/Commit/Zeile oder gemessene Zahl. Interpretation = als
> solche markiert. Unbekannt = offen. Subagenten-Analysen waren geplant, scheiterten aber am
> LLM-Kontingent; die vier Audits wurden vom Lead selbst geführt (Konfidenz: mittel, da keine
> unabhängige zweite Abschrift).

---

## I. Executive Assessment

**Was passierte, in einem Satz:** Ein Team aus zwei Menschen und mehreren Agenten hat in drei
Tagen eine klassische CV-OCR-Pipeline von 0.348 auf **0.9971 (dev)** gebracht — und am letzten
Tag selbst gemessen, dass dieselbe Pipeline auf echten Tabellen **0.26–0.52** erreicht.

**Was gutging:**
- Die klassische Pipeline (`tablesalt/`) ist die stärkste Lösung *auf der Benchmark-Verteilung*
  und die einzige, die offline im Container läuft (520 MB, 1.1–1.4 s/Tabelle, `--network none`).
- Die Fehleranalyse ist ehrlich und kostenbewusst: `collapsed-header-row` = 100 % der dev-QA-Fehler,
  Unicode-Dash +0.0124, illegales numerisches `cs=2` +0.0055.
- Drei **negativ getestete** Ideen mit korrektem Design (Router, Preprocessing, Labor) — die
  negativen Antworten sind die wertvollsten Artefakte.
- Die **Kontaminations-Entdeckung** (postprocess auf 120 Tabellen) wurde selbst gemeldet und als
  zentraler Fund deklariert, nicht vertuscht.
- Eine **externe Real-Eval** mit 5 öffentlichen Datensätzen, inkl. Lizenz-Prüfung und
  Sampling-Einschränkung.

**Was schiefging:**
- Die Real-Eval zeigt: Der Score war eine Aussage über den Generator, nicht über Tabellen.
- `dev` und `val96` waren nicht mehr Holdouts; die Relevanzschwelle von 0.005 wurde von einer
  Render-Lücke von 0.038 überboten.
- Das Autoresearch-Labor wurde gebaut, bevor ein Messweg existierte — **0 Läufe**, Abbruch.
- Die Abgabe-Commits liegen unter „Samuel Fleig (via Agent)"; die 16 ADRs wurden **nachträglich
  rekonstruiert**. Das ist transparent, aber es senkt den Wert der ADRs als Entscheidungsdokumente.

**Was am wichtigsten ist:** Die Projektidee wurde vor dem ersten Commit richtig gefasst
(Struktur > OCR). Die größte Erkenntnis war nicht technisch, sondern methodisch: *„Ein Set, das
zum Wählen benutzt wird, ist ein Trainingsset."* Und die ehrlichste Zahl des Projekts steht nicht
im Repo, sondern im Transcript der Abgabe: **0.26–0.52 auf real**.

**Offen:** Das offizielle Hackathon-Ergebnis (Platz, Hidden-Score) ist im Repo **nicht dokumentiert**.
Die einzige Hidden-Zahl (TEDS 0.882 / QA 0.759) ist als `reported` aus einer anderen Session
markiert und nie hier reproduziert.

---

## II. Wie ich gearbeitet habe

### Stärken (belegt)

1. **Framing vor Code.** Die Sprechnotiz vom 20.11. formuliert das Problem, die Kernfrage und die
   Architektur *vor* dem ersten Commit — und die Projektgeschichte folgt exakt dieser Diagnose.
   Keine Scope-Expansion um ihrer selbst willen, sondern eine korrigierende.
2. **Messregel als Selbstverpflichtung.** `PLAN.md`: „every step produces a number". Konsequent
   umgesetzt in `MEASUREMENTS.md`, `docs/RESULTS.md`, Null-Experiment vor dem ersten Δ.
3. **Selbstkorrektur ohne externen Druck.** Render-Lücke, Winner's Curse, Kontamination: alles
   selbst gefunden und selbst gemeldet. Das ist selten und wertvoll.
4. **Deployment als Zahl.** Version- und Plattformsdeltas (0.7124 vs. 0.7268) werden genannt,
   statt behauptet; `--network none` und Image-Größe werden gemessen.

### Engpässe (belegt)

1. **Viele parallele Linien, späte Entscheidung.** VLM (MLX, host-only), KV-Pipeline (CPU,
   containerfähig), TATR-CUDA, zwei Laborketten, 7 Branches, 4 Worktrees. Die Entscheidung, was
   eingereicht wird, wird erst in ADR-017 nachträglich begründet.
2. **Automatisierung vor Messweg.** Das Labor war eine schöne Architektur ohne lokalen Messpfad;
   der erste Lauf verbrannte das Budget und wurde abgebrochen. Dieselbe Fehlerklasse wiederholt
   sich in dieser Retrospektive (Subagenten ohne Kontingent).
3. **Agenten-Output ohne Vier-Augen.** Das Kernpaket `tablesalt/` stammt aus einem einzigen
   Agenten-Commit. Kein Beleg für ein unabhängiges Review. Für eine Hackathon-Abgabe
   akzeptabel, für behauptete Kompetenz problematisch.
4. **Dokumentation nachträglich.** „16 ADRs reconstructed from history and measurements" —
   die ADRs beschreiben *was*, aber nicht mehr *warum damals*.

### Drei Gewohnheiten, die halfen / drei, die hinderten

| half | hinderte |
|---|---|
| Jede Änderung bekommt eine Zeile mit Zahl | Parallele Linien ohne frühes Kill-Kriterium |
| Negative Ergebnisse werden gefeiert, nicht begraben | Infrastruktur bauen vor Messpfad |
| Der Scorer ist unantastbar (kein zweites Lineal) | Delegation ohne Review oder Re-Implementierung |

**Konsequenz, keine Persönlichkeitsdiagnose:** Die Produktivität war hoch, solange die Arbeit
innerhalb einer Linie mit direktem Messweg lief. Sie kollabierte genau dort, wo Infrastruktur
gebaut wurde (Labor, Subagenten), weil der Messweg fehlte oder das Kontingent nicht reichte.

---

## III. Wie das Projekt lief

**20.11. — Framing und erste Messung.** Kick-off 11:29, Sprechnotiz, `PROBLEM.md`, `PLAN.md`.
Erste Pipeline (VLM-Board, 22 Modelle). TATR-Fusion (0.7268). MinerU2.5 1.2B springt auf 0.9659.
Oracle-Experiment: TATR-Struktur-Ceiling 0.9365 → *„Struktur ist nicht der Engpass, Text ist es."*
Nachts: `P0..P5` (0.9659 → 0.9862), `ERRORS.md`.

**21.11. — Die Geräte beginnen sich zu bewegen.** Zweite Fusion (0.7268), Coherence-Layer
(+0.0215 val96, 0 Regressionen). Dann die drei Instrumenten-Funde: Null-Experiment (MDE 0.0013),
Render-Lücke (0.038), Kontamination. Hidden-Zahl 0.882/0.759 wird als `reported` registriert.
Lexikon-Vorzeichenwechsel (−0.032 synthetisch / +0.0067 OOD). Router-Experiment negativ
(+0.00032, KI enthält 0; Oracle 0.0013). Labor-Abbruch. Abend: CUDA-Submission-Container (3.56 GB)
und P0..P5-Commit.

**22.11. — Der letzte Beweis.** 01:39 Real-Eval (ADR-017): 0.26–0.52 TEDS, TEDS-S 0.45–0.65,
Cell-F1 0.07–0.18, 1.1–1.4 s/Tabelle. Danach: Lint, PDF-Input, World-Readable-Fix,
Container-Pin, 16 ADRs, Reviewer-Pfad.

**Falsche Zuversicht, ehrlich notiert:** Die 0.9971 war nie ein Generalisierungsversprechen —
sie war eine Zahl auf `dev`, entwickelt auf `dev + val96`. Das Projekt hat das selbst erkannt,
bevor es jemand von außen tue.

**Ist die Abgabe die stärkste Lösung?** Auf der Benchmark-Verteilung: **ja** (0.9971 > 0.9862,
und die VLM-Linie ist ohne Host-Server nicht offline lauffähig). Als Aussage über Robustheit:
**nein** — sie ist die am stärksten an den Generator angepasste Komponente.

**Vier Erfolgsarten, getrennt:**

| Erfolg | Bewertung |
|---|---|
| 1. Hackathon-Ergebnis | **unbekannt** — nicht dokumentiert, Hidden-Zahl nur berichtet |
| 2. Technische Fähigkeit | synthetisch sehr hoch (0.9971), real niedrig (0.26–0.52) |
| 3. Wissenschaftliches Verständnis | **stark**: Kontamination, OOD-Vorzeichenwechsel, negative Router-Antwort, Null-Experiment |
| 4. Wiederverwendbare Assets | **mittel**: `eval/real/`-Harness und ADR-Methode sind wiederverwendbar; die Pipeline selbst ist generatorspezifisch |

---

## IV. Wie wir zusammengearbeitet haben

**Drei Systeme, getrennt bewertet.**

**Mensch ↔ Mensch:** Zwei nachweisbare Menschen — Samuel und Enes (Team-14). Enes baute einen
eigenen `tableparser` (0.9704 dev / 0.9336 val96); Samuel baute darauf den Coherence-Layer
(0.9774 / 0.9551, 0 Regressionen). Die Schnittstelle war sauber und wird namentlich dokumentiert.
Mo (1. Semester) war beim Kick-off dabei, seine Rolle ist unbelegt; „Ahmed" erschien nicht.
**Nicht belegbar:** Rollen, Entscheidungswege, Konflikte, Workload-Balance.

**Mensch ↔ Agent:** Intensiv und gezielt. `Claude` schrieb das Kernpaket `tablesalt/` und den
Selfcheck-Router; `Arcoy` baute Tools/Tests; die 6 Abgabe-Commits laufen als „via Agent".
Die Ergebnisse wurden gemessen, nicht vertraut — aber nicht unabhängig geprüft.

**Agent ↔ Agent:** Ausgelegt, nie gelaufen. 3 Achsen, Promotion-Gate mit Holm-Korrektur, 0 Läufe,
Abbruch mit klarer Ursache („alle LLM-Kontingente leer"). Die technische Nebenarbeit (CORAL-Shim)
ist real, aber für einen Lauf, der nie stattfand.

**Einfluss der Agenten auf die menschliche Zusammenarbeit:** Die Schnittstelle Mensch↔Agent
wurde zur Flaschenhals-Ressource (Kontingente). Das Labor und diese Retrospektive scheitern am
selben Limit. Ob das die Teamdynamik verändert hat, ist nicht belegbar.

**Explizite Unbekannte:** siehe `C_Collaboration.md` §6 — u. a. ob Enes' `tableparser` in der
Abgabe war, wer die VLM-Auswahl (22 Modelle) traf, ob registriert wurde.

---

## V. Was ich gelernt habe — und was als Nächstes kommt

**Nachgewiesen** (eigene Worte/Entscheidungen mit Beleg): Problemframing Struktur > OCR;
TEDS/TEDS-S/Cell-F1/QA und ihr Gebrauch; Evaluationsdesign (MDE, Null-Experiment, Paartest);
Data Leakung; Distribution Shift; Generator-Verständnis; Reproduzierbarkeit/Deployment.

**Ansatzweise:** klassische CV/Morphologie (gesagt und gesteuert, nicht selbst gebaut);
TATR-Fusion (Diagnose stark, Modellierung delegiert); Router-Experiment (sauber, negativ);
Agenten-Orchestrierung (konzipiert, 0 Läufe).

**Nur Exposure:** Mixture-of-Experts; VLM-Fine-Tuning; das Labor selbst.

**Die größte Lücke:** Der Abstand zwischen *delegieren* und *können*. Das Projekt hat gezeigt,
dass Samuel exzellent messen, framen und dokumentieren kann — und dass der Code, der die
Zahlen produziert, teils nicht seine Hände durchlaufen sind.

---

## Sechs Takeaways (jeweils mit Beleg)

1. **Der Score war eine Aussage über den Generator.** `eval/real/` ADR-017: 0.26–0.52 real vs.
   0.9971 synthetisch.
2. **Ein benutztes Set ist ein Trainingsset.** `LAB.md` §1, `events.ts` „contamination-found".
3. **Absolute Zahlen sind nur paarweise gültig.** Render-Lücke 0.038 ≈ 7,6× der Relevanzschwelle.
4. **Negativ-Ergebnisse sind die wertvollsten.** Router +0.00032 (KI enthält 0), Oracle-Decke
   0.0013 — die Architektur wurde *vor* dem Lernen als nicht tragfähig erkannt.
5. **Deployment ist Teil der Zahl.** 0.7124 (Container) vs. 0.7268 (Host); `--network none`
   geprüft; 520 MB Image.
6. **Agenten ersetzen keine Überprüfung.** „via Agent"-Commits und nachträglich rekonstruierte
   ADRs sind transparent, aber nicht prüfbar.

## Drei Praktiken, die bleiben sollten

- Eine Zahl pro Änderung, zwei Sets (und ein frisches, nie benutztes).
- Der Scorer ist unantastbar; keine zweiten Lineale.
- Negativ-Ergebnisse werden wie Positiv-Ergebnisse dokumentiert und behalten.

## Drei konkrete Änderungen fürs nächste Hackathon

1. **Frühes Artefakt-Beschluss.** Am Tag 1 festlegen, welche Linien in die Abgabe dürfen; alle
   anderen bekommen ein Kill-Kriterium und eine Frist.
2. **Messpfad vor Infrastruktur.** Kein Labor/Subagenten/Plugin, bevor ein lokaler Lauf mit
   Kontingent-Plan existiert (Kontingente explizit budgeten).
3. **Review-Pflicht für delegierten Kerncode.** Ein Feature, das in die Abgabe geht, wird einmal
   eigenhändig nachgebaut oder Zeile für Zeile reviewt — und das wird dokumentiert.

## Eine zentrale offene Frage

**Welche Generator-Eigenschaft trägt wie viel der realen Kollaps?**
Die Real-Eval zeigt *dass* die Annahmen brechen (Schriftgröße, Rechtsbündigkeit, Wortlisten,
ein Zahlenformat), aber nicht *welche*. Eine Ablation, die genau eine Eigenschaft wegnimmt und
misst, würde aus einer guten Retrospektive eine generalisierbare Methodik machen.

---

## Anbindung an die Website (keine Änderung ohne Freigabe)

Vorschläge für `tablesalt-doc/site/src/content/events.ts`:

- **Tech-Timeline:** den ADR-017-Stand (0.26–0.52 real, TEDS-S 0.45–0.65) als eigenen technischen
  Meilenstein nach „submission-container" — mit `evidence: 'measured-official'` und Quelle
  `eval/real/`.
- **Learnings-Timeline:** „Ablation statt Modellwahl" als Lern-Event (Konsequenz der
  Generator-Spezifität), plus „Agenten-Kontingent ist eine Ressource, keine Unendlichkeit"
  (aus `PILOT_REPORT.md` Abbruch + dieser Retrospektive).
- **Story-Timeline:** das Interview (sobald beantwortet) als Schluss-Evidence mit `perspective`,
  nicht als Neubewertung der Zahlen.

**Nicht anfassen:** die drei Seiten bleiben unverändert, bis die Schlussfolgerungen genehmigt sind.

---

## Evidenzlücken und Interview

**Vorläufig offen (werden durch das Interview geschlossen):**
1. Welches Artefakt wurde tatsächlich eingereicht — CPU-Pipeline (`grokbot-abgabe`) oder der
   CUDA-TATR-Container (`feat/vlm-ocr-bench`)?
2. Gibt es ein offizielles Ergebnis (Platz, Hidden-Score)? Wenn ja: welcher Lauf?
3. Gehört die Hidden-Zahl 0.882/0.759 zu welchem Artefakt?
4. Subjektiv: wann produktiv, was frustrierte, wo Verlust der Kontrolle über Agenten,
   Entscheidungen mit Reue, stolz unabhängig vom Score.

**Erst nach diesem Interview wird die persönliche Endfassung geschrieben.**
