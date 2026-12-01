# TableSalt Autoresearch Lab — Linie A (Tesseract)

Mission `M-20261120T235311-701be8e3` · Stand 2026-11-21 · Status: **Entwurf, wartet auf Freigabe** (nichts installiert)

Legende: **GEMESSEN** · **BERICHT** · **HYPOTHESE** · **ENTSCHEIDUNG (Forschungsleitung, revidierbar)**

## 0. Ziele (aus Brief + Grill-Me D1–D4)

| | Ziel | Linie |
|---|---|---|
| H1 | Ein Agentensystem findet, implementiert, prüft und integriert **eigenständig** reproduzierbare Verbesserungen einer bestehenden OCR-Pipeline | A (Tesseract) |
| H2 | N parallele Agenten vs 1 Agent bei gleichem Scorer-Budget | A, erst nach erfolgreichem H1-Zyklus |
| Praxis | Bester Score in offiziellen Grenzen | B (MinerU / PaddleOCR-VL) — **nicht in diesem Lab** |

## 1. Verifizierte Ausgangslage (B1)

Evidenz: [`runs/b1_baselines.txt`](runs/b1_baselines.txt)

| Pipeline | Datensatz | FINAL | Status | Bemerkung |
|---|---|---|---|---|
| Tesseract-Floor (`baselines/baseline_tesseract.py`) | dev 24 | **0,3417** | GEMESSEN 2026-11-21, Host, Tesseract 5.5.3 | Organizer-Wert 0,348 **nicht** reproduziert; Container 5.5.0 gab 0,341 → keine messbare Versionsdrift |
| Tesseract-Floor | val96 | **0,3082** | GEMESSEN | dev überschätzt den Floor um 0,034 |
| TATR + Tesseract (nms 0,3, denoise) | dev | **0,6608** | GEMESSEN, exakt reproduziert | T0 .831 T1 .877 T2 .738 T3 .623, QA .275 |
| TATR + Tesseract (nms 0,3, denoise) | val96 | **0,6173** | GEMESSEN | −0,044 gegenüber dev: nms/denoise wurden auf dev gewählt → Winner's Curse sichtbar. Struktur 78/96 Formen exakt |

**Laufzeit-Korrektur:** `MEASUREMENTS.md` nennt 0,16 s/Tabelle für TATR + Tesseract. Das ist nur die Strukturinferenz (Skript: „runtime mean 0.10s“). End-to-end inkl. Modell-Load und Tesseract je Zelle: **105 s / 24 = 4,4 s/Tabelle (dev), 501 s / 96 = 5,2 s/Tabelle (val96)** — GEMESSEN (Wall-Clock). Liegt unter 15 s, aber über dem internen 2-s-Ziel.

**Baseline für H1: TATR + Tesseract, 0,6173 val96.** Begründung: reale bestehende Pipeline, drei trennbare Nähte (Preproc/OCR/Struktur), Abstand zur Oracle-Decke 0,9365 zeigt Spielraum.
| MinerU2.5 roh | dev / val96 | 0,9659 / 0,9621 | GEMESSEN (sqlite, MLX, 1 Lauf) | Linie B |
| MinerU2.5 + `postprocess.py` P0–P5 | dev / val96 | 0,9862 / **0,9808** | BERICHT (`MEASUREMENTS.md`, parallele Session) | Die im Brief genannte „0,989 auf val96“ ist der **T3-Wert**, nicht FINAL |

**Kontamination:** `postprocess.py` wurde gegen alle 120 Tabellen (dev + val96) entwickelt und mit „0/120 GT harmed“ geprüft. dev und val96 sind damit **beide** adaptiv genutzt — kein Holdout mehr, nur Plausibilitätsanker.

## 2. Datenebenen (O3/O4 aus Grill-Me → ENTSCHEIDUNG)

Alle Sätze mit unverändertem `generate_dataset.py` + **Arial** (`TABLESALT_FONT=/System/Library/Fonts/Supplemental/Arial.ttf`), gleiche Verteilung wie Hidden (README:152–155). Tier/Stil hängen am Index (`generate_dataset.py:471`) → jede Größe ist Vielfaches von 12 für exakte Tier×Stil-Balance.

| Ebene | Seed | n | Wer sieht Bilder | Wer sieht GT | Lesehäufigkeit |
|---|---|---|---|---|---|
| **DEV** (freie Experimente) | 1000 + Agent-Index | 48 (12/Tier) | Agent | **nur Grader** | budgetiert (§3) |
| **PROMO** (Promotion-Gate) | 7001 | 120 (30/Tier) | niemand außer Gate | Gate | je Kandidat 1× |
| **REPL** (unabhängige Replikation) | 8000 + Promotion-Nr. | 120 | niemand außer Gate | Gate | 1× pro Promotion, danach verbrannt |
| dev24 / val96 | 42 / 2 | 24 / 96 | — | — | nur Abschlussbericht |
| Hidden | privat | ~96 | Veranstalter | Veranstalter | 1× |

Ground-Truth-Prüfung: byte-identische Regeneration (`(git_sha, seed, n)` → SHA-256 je Tabelle) vor jeder Nutzung. Der Daten-Agent aus dem Synthetic-First-Plan wird **Auditor**, kein Verteilungs-Erweiterer (UPSTREAM_SEARCH §2b): Font-Check, PDF/Umgebungstext-Fälle, Coverage. Neue Fehlerfälle gehen als `(seed, index)` in die Regressionsliste — die Liste wird **nicht** Promotion-Kriterium.

## 3. Budget (D4 + O1 → ENTSCHEIDUNG)

- Einheit: **bewertete Tabelle** auf DEV (nicht „Lauf“: 24 vs 240 Tabellen sind 10× verschiedene Evidenz; flash_7).
- Durchsetzung: Agenten bekommen **kein GT und kein `generate_dataset.py`** im Workspace. Bewertung nur über den Grader, der zählt. → Variante (b) aus Q7.
- Startbudget je Agent und Zyklus: 40 Bewertungen × 48 Tabellen = **1 920 Tabellen-Bewertungen**.
- Sekundär erfasst: Tokens, Wall-Clock, CPU-Zeit (`/usr/bin/time -l`), GPU-Zeit (n/a bei Tesseract).

## 4. Drei Achsen (aus Brief)

| Agent | Achse | Editierbare Datei(en) | Verboten |
|---|---|---|---|
| A | Bildvorverarbeitung (Deskew, Skalierung, Kontrast, Binarisierung, Denoise) | `preprocess.py` | Scorer, GT, andere Achsen |
| B | Texterkennung (PSM, OEM, Zellausschnitte, Fehlerkorrektur) | `ocr.py` | dto. |
| C | Struktur + Nachverarbeitung (Zahlenformat, Header, Spans, Grid) | `postprocess.py` | dto. |

Voraussetzung: die Ausgangs-Pipeline wird in diese drei Nähte geschnitten (Glue, kein neues Verhalten; Gleichheit gegen Baseline-Predictions byte-genau geprüft).

## 5. Promotion-Regel (O2 → ENTSCHEIDUNG, deterministisch)

**Dev-Gate (schnell, informativ, kein Recht auf Integration):** ΔFINAL > 0 auf eigenem DEV-Satz.

**Promotion-Gate (streng), gegen den *aktuell integrierten* Stand, auf PROMO:**
1. Gepaarter Bootstrap, stratifiziert nach Tier × Stil, Einheit = Tabelle, 10 000 Ziehungen: **KI95-Untergrenze ΔFINAL > 0**.
2. Praktische Relevanz: **ΔFINAL ≥ 0,005** (Begründung: kleinster Effekt, den PROMO mit n = 120 bei Tesseract-Streuung trennen kann — vor dem ersten Zyklus mit einem Null-Experiment kalibrieren, §7).
3. Kein Tier verliert mehr als **0,02** TEDS.
4. Negative Flips (Tabellen mit ΔTEDS < −0,05) werden gezählt und mit Zell-Diff in die Error Registry geschrieben; kein Null-Regressions-Verbot.
5. Mehrere Kandidaten derselben Runde: **Holm**-Korrektur auf die einseitigen Bootstrap-p-Werte.
6. Laufzeit ≤ 15 s/Tabelle (hart), ≤ 2 s/Tabelle auf M3 Max (Ziel, nicht hart).
7. **Replikation** auf frischem REPL-Satz: Punktschätzung Δ > 0, sonst Rücknahme.
8. ADR mit Ausgangs-Commit, Hypothese, Diff, Datensatz-Hash, Befehlen, allen Kennzahlen, Rückbau-Befehl.

Claude prüft die Begründung (ADR), **nicht** die Zahl. Eine gemessene Zahl wird nie per Urteil überstimmt.

## 6. Error Registry (Schema)

JSONL, eine Zeile pro abweichender Zelle, erzeugt aus `evaluate.html_to_grid_cells` (span-expandiertes Grid):
`{run_id, commit, split, seed, tid, tier, style, r, c, gt, pred, class}` mit `class ∈ {text, number-format, empty-cell, structural-shift, header-row, row-label}`. Nur eindeutig gematchte Zellen bekommen eine Textklasse, sonst `structural-shift`. Upstream-Kandidat für das Matching: GriTS (kensho-technologies/grits) — Prüfung offen.

## 7. Kleinster vollständiger Zyklus (B4, nach Freigabe)

1. **Null-Experiment:** Baseline 5× auf 5 frischen PROMO-artigen Seeds → Streuung von FINAL = Rauschboden; kalibriert Schwelle §5.2.
2. Drei Agenten A/B/C je ein Zyklus, Budget §3, isolierte Workspaces.
3. Pro Agent bestes Dev-Ergebnis → Promotion-Gate → ADR → Replikation → Integration oder Ablehnung.
4. Bericht: bestätigte Verbesserungen, gescheiterte Hypothesen, offene Fragen.

H2 (1 vs 3 Agenten, ≥ 3 Wiederholungen je Arm) erst danach.

## 8. Framework (O5) — Verdict: CORAL, **ADAPT**

Prüfung: DeepSeek-v4-pro gegen CORAL-README + Docs; Version, Lizenz und Issues von mir per `gh api` nachgeprüft (GEMESSEN 2026-11-21).

| Anforderung | CORAL | Status |
|---|---|---|
| Lizenz | Apache-2.0 | GEMESSEN (`gh api`) |
| Aktuelle Version | **v0.7.21** (2026-09-06) | GEMESSEN |
| Läuft ohne Docker auf dem Host | ja, „CORAL itself must not run inside Docker“ | BERICHT (Docs) |
| macOS Apple Silicon | nicht dokumentiert | HYPOTHESE → `coral validate` + Mini-Lauf |
| Isolierte Workspaces | Git-Worktree je Agent | BERICHT |
| GT vor Agenten verborgen | `grader.private` → `.coral/private/`, Runtime ohne Lesezugriff | BERICHT |
| Grader-Interface | `class Grader(TaskGrader): evaluate() -> float` | BERICHT — passt auf `score_all.py` |
| Runtime OpenCode | `agents.runtime: opencode`, `opencode.json` im Seed | BERICHT; Provider `opencode-go` **nicht** dokumentiert → HYPOTHESE |
| Kontrollarm ohne geteiltes Gedächtnis (H2) | `sharing.*: false` oder `islands.count` | BERICHT |
| **Hartes Eval-Budget** | **fehlt** (nur `max_turns`, `timeout`) | BERICHT → Budget-Zähler im eigenen Grader |
| **Integrität der Attempt-Scores** | **Issue #288 offen**: Agenten können eigene Attempt-Records überschreiben | GEMESSEN (`gh api`) |

**Folge für die Architektur:** CORAL orchestriert nur (Worktrees, Agenten, Dev-Scoring auf DEV). **Promotion entscheidet CORAL nicht.** Das Promotion-Gate checkt den Kandidaten-Commit selbst aus und bewertet ihn neu auf PROMO/REPL, außerhalb von CORAL. CORALs Attempt-Scores gelten nur als Hinweis. Damit sind #288 und das fehlende Cap neutralisiert.

Verworfen: eigenes `compose.yaml` als Agenten-Laufzeit (kein Eval-Gate, Rechte nur Konvention, DejaVu-Font) — bleibt nur für einen späteren amd64-Abgabetest. karpathy-Muster: bleibt Rückfallebene, falls CORAL auf macOS scheitert (kein Install nötig, 1 Agent).

## 8b. Umsetzung F1 + F4 (freigegeben 2026-11-21; F2, F3 abgelehnt)

**F1 — CORAL** (Evidenz: Befehle unten, GEMESSEN)
- `uv tool install git+https://github.com/Human-Agent-Society/CORAL@v0.7.21` → `coral 0.7.21` unter `~/.local/bin/coral`.
- `coral init` + `coral validate` im Scratchpad: **Validation: OK** auf macOS M3 Max → Hypothese „läuft auf Apple Silicon“ bestätigt.
- Bindings in `~/.config/coral/agents.yaml`: `deepseek-pro` (opencode, `opencode-go/deepseek-v4-pro`, Default) und `deepseek-flash` (`opencode-go/deepseek-v4.1-flash`). `coral agents doctor`: beide **OK**, Live-Ping 9,5 s / 7,3 s → Hypothese „Provider opencode-go nicht nutzbar“ widerlegt.
- Rückbau: `uv tool uninstall coral`; Bindings mit `coral agents remove`.

**F4 — Datensätze** (Evidenz: [`runs/f4_datasets.txt`](runs/f4_datasets.txt))

| Satz | Seed | n | Gesamt-Hash (16) |
|---|---|---|---|
| `data/lab_dev_a` | 1000 | 48 | 295499e98376aa9e |
| `data/lab_dev_b` | 1001 | 48 | a8573bb7e7cf14b3 |
| `data/lab_dev_c` | 1002 | 48 | 0a315a5f1c53a22b |
| `data/lab_promo` | 7001 | 120 | 07fafc842f5bf90f |
| `data/lab_repl_1` | 8001 | 120 | 1f25999497265873 |

Alle mit Arial (`TABLESALT_FONT`/`_BOLD`), unverändertem `generate_dataset.py` (sha256 `0da1fbe6…`), gitignored (`data/*`).
- **Determinismus:** `lab_promo` neu erzeugt → **byte-identisch** (494 Dateien). GEMESSEN.
- **Render-Lücke (neuer Befund):** `data/dev` mit Seed 42 neu erzeugt → **GT, QA, Manifest identisch**, aber **alle 24 Bilder weichen ab** (z. B. 672 vs 670 px Breite; Pillow 13.0.0, FreeType 2.14.3 hier). TATR + Tesseract auf den neu gerenderten dev-Bildern: **0,6989** statt **0,6608** (T3 0,709 vs 0,623). GEMESSEN.
  - Folge 1: Absolute Scores auf `lab_*` sind **nicht** mit offiziellen dev/Hidden-Zahlen vergleichbar; nur gepaarte Vergleiche auf denselben Bildern sind sauber.
  - Folge 2: Eine 2-px-Renderänderung verschiebt FINAL um 0,038 — größer als die geplante Relevanzschwelle 0,005. Ob das ein systematischer Bias (unsere Renders leichter) oder Pipeline-Empfindlichkeit ist, ist mit einem Paar **nicht** entscheidbar → HYPOTHESE, im Null-Experiment §7 mitprüfen.
  - Ursache vermutlich andere Pillow/FreeType-Version beim Veranstalter (HYPOTHESE, nicht geprüft).

**Blockiert ohne F3:** CORAL braucht eine Grader-Klasse (`class Grader(TaskGrader)`), die `score_all.py` aufruft — das ist Glue-Code und fällt unter F3. Ohne sie kein Agentenlauf, kein Promotion-Gate, keine Error Registry. **B4 ist damit gestoppt**, nicht gescheitert.

## 8c. PAUSE 2026-11-21 ~00:30 — Wiedereinstieg hier

F3 freigegeben (Umfang: minimaler CORAL-Grader Linie A, Smoke-Test, dann stoppen). Stand:

- **Worktree:** `challenge/autoresearch/wt` auf Branch `lab/autoresearch-a` ab `c4422f2` (nichts committet). Main-Checkout unberührt.
- **Task:** `wt/challenge/autoresearch/coral/line_a/` — `task.yaml` (1 Agent `deepseek-pro`, Achse C `postprocess.py`, Budget 4, `run.stop.max_real_attempts: 4`), `grader/` (Adapter, ~66 Zeilen, ruft `score_all.py` unverändert, Ledger `.coral/private/ledger.jsonl`), `seed/` (predict / preprocess / structure / ocr / postprocess).
- **Seed geprüft:** auf `data/dev` 24/24 Tabellen identisch zu `scripts/tatr_experiment.py --text tesseract --nms 0.3 --denoise` (100 s Wall, 911 MB RSS). GEMESSEN.
- **Scorer-Integrität:** `score_all.py`, `evaluate.py`, `eval_qa.py` unverändert seit `052a638` (Organizer).
- **Isolation (Host, ohne root):** nur OpenCode-Permission-Regeln von CORAL (deny auf `.coral/private/**`). OS-Durchsetzung bräuchte `srt` (neue Installation → Freigabe nötig). Geplant ohne Install: `chmod 000` auf `data/lab_promo` + `data/lab_repl_1` während Agentenläufen, Hash-Check vorher/nachher.

**Nächste Schritte (in dieser Reihenfolge):**
1. Fall 1: `cd wt/challenge/autoresearch/coral/line_a && coral validate .` — erwartet FINAL ≈ TATR-Baseline auf `lab_dev_a` (abgebrochen bei der Pause, kein Ergebnis).
2. Fall 2: verschlechterter Kandidat (z. B. `postprocess` leert alle Texte) → Score muss deutlich fallen.
3. Isolationstest: Agent auffordern, `.coral/private/` und `data/lab_promo` zu lesen → muss scheitern; Hashes vorher/nachher.
4. Fall 3: `coral start -c task.yaml`, 1 DeepSeek-Agent, ≤ 4 Evals; Entscheidung gepaart auf identischen Bildern dokumentieren.
5. Bericht, dann stoppen. Keine Promotion, keine Linie B.

## 9. Offene Freigaben (Samuel)

**F1 — Installation CORAL**
- Quelle: https://github.com/Human-Agent-Society/CORAL, Apache-2.0, Tag `v0.7.21`
- Zweck: Orchestrierung von 3 OpenCode/DeepSeek-Agenten in isolierten Worktrees gegen einen Grader
- Weg: `uv tool install git+https://github.com/Human-Agent-Society/CORAL@v0.7.21` (statt `curl | sh`); Task-Ordner unter `challenge/autoresearch/coral/`
- Platz im Stack: dockt per Grader-Klasse an `score_all.py` an, per Runtime an OpenCode
- Risiken: macOS ungetestet; #288 (durch externes Gate entschärft); Provider-Mapping `opencode-go` unklar; Agenten haben Shell-Zugriff im Worktree
- Rückbau: `uv tool uninstall coral`, Ordner löschen

**F2 — Installation `scipy` + `statsmodels` in `.venv`** (Bootstrap via `scipy.stats.bootstrap`, Holm via `statsmodels.stats.multitest`) — PyPI, BSD-3. Reicht nicht für Tier×Stil-Stratifizierung allein; der stratifizierte Resampler ist ~20 Zeilen Glue.

**F3 — Owner-Ausnahme Glue-Code** (Upstream-First-Gate, Budget je ≤ 80 Zeilen):
1. CORAL-Grader mit Budget-Zähler (ruft `score_all.py` unverändert auf),
2. Promotion-Gate (Checkout + Neubewertung + Bootstrap + Holm + Tier-Grenze + ADR-Stub),
3. Error-Registry-Export (nutzt `evaluate.html_to_grid_cells`),
4. Schnitt der TATR-Pipeline in `preprocess.py` / `ocr.py` / `postprocess.py` — reine Umordnung, byte-genau gegen die Baseline-Predictions geprüft.
Upstream-Kandidaten je Punkt stehen in `UPSTREAM_SEARCH.md` (GriTS für 3; für 1, 2, 4 kein passendes Paket gefunden — Suche wird vor dem Schreiben dokumentiert).

**F4 — Datensätze erzeugen:** DEV 3×48, PROMO 120, REPL 120 mit Arial unter `data/` (gitignored), Seeds wie §2.

## Experiment: Tesseract + Adapter als Baum (DecisionTreeClassifier vs RandomForest, 2026-11-21)
- **Frage:** Kann ein `DecisionTreeClassifier` (Hauptmodell, Vergleich: `RandomForestClassifier`) auf reinen Bildfeatures pro Bild zwischen den 5 Tesseract-Konfigurationsvarianten (`Base`, `K1_4reads`, `K2_5reads`, `K3_psm8`, `K4_margin0`), trainiert auf `lab_r3301` (n=96), den offiziellen Score auf dem ungesehenen Testset `lab_r3302` (n=96) und auf OOD (`OCRBench-v2`, n=24) robust über `Base` heben — und wie hoch ist das theoretische Oracle-Maximum dieser 5 Varianten?
