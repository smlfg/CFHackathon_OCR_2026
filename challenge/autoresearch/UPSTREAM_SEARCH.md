# UPSTREAM_SEARCH — TableSalt Autoresearch

Mission `M-20261120T231408-1d6ed0e0` · Stand 2026-11-20 · Status: **Grill-Me von Samuel beendet nach Q7** (Q7 unbeantwortet)

## Entscheidungsstand

| ID | Entscheidung | Status |
|---|---|---|
| D1 | Forschungsziel: Nachweis, dass agentische Autoresearch eine bestehende Pipeline reproduzierbar verbessert; Linie A (Tesseract) ≠ Linie B (MinerU) | entschieden |
| D2 | Referenzplattform Mac M3 Max + Metal; RTX-Ziel nur approximiert; 2 s/Tabelle = internes Iterationsziel, offiziell 15 s | entschieden (Risiko akzeptiert) |
| D3 | Kontrollbedingung: 1 Agent vs N Agenten bei gleichem Budget (Agenten vs Samuel aus Zeitgründen verworfen) | entschieden |
| D4 | Budget = Scorer-Aufrufe; Tokens + Wall-Clock sekundär | entschieden |
| O1 | Q7: welche Aufrufe zählen, wer zählt, pro Lauf oder pro Tabelle | **offen** |
| O2 | Promotion-Regel (Netto-Gate mit Regressionsbudget vs Zero-Regression) | **offen**, Claude-Empfehlung im Grill-Log |
| O3 | Rolle Daten-Agent (Auditor statt Verteilungs-Erweiterer), Font Arial im Container | **offen**, Recherche-Empfehlung §2b |
| O4 | Wiederholungen pro Arm (Literatur: ≥ 3 bis ≥ 10) | **offen** |
| O5 | Framework: CORAL vs karpathy-Muster vs eigenes compose | **offen** |

Legende: **GEMESSEN** = Repo-Datei + Zahl · **BERICHT** = Doku/anderer Agent, nicht nachgeprüft · **HYPOTHESE** = ungeprüft.

## 0. Repo-Evidenz vor der Recherche

| Aussage | Status | Beleg |
|---|---|---|
| MinerU2.5 1.2B: FINAL 0,9659 dev (24), 0,9621 val96, 2,6 s/Tabelle | GEMESSEN | `metrics/metrics.sqlite` Runs `mineru2.5-1.2b__dev__9e485ad5`, `__val96__9e485ad5` |
| … aber `runtime=mlx`, bf16, Apple Silicon, ein Lauf, Git `7e0d32b` + dirty Tree | GEMESSEN | gleiche Zeilen, Spalten `runtime`, `git_sha` |
| MinerU im Ziel-Docker (linux/amd64, CUDA, RTX 4070, offline) | **nicht gemessen** | — |
| Bootstrap dev, stratifiziert nach Tier, 5000×: MinerU-KI95 [0,943; 0,984] | GEMESSEN (eigene Rechnung auf sqlite-Tabellenwerten) | Skript siehe Grill-Log |
| MinerU − PaddleOCR-VL = +0,009, KI95 [−0,017; +0,038] → nicht signifikant | GEMESSEN | dto. |
| MinerU − Chandra = +0,002, KI95 [−0,017; +0,018] → nicht signifikant | GEMESSEN | dto. |
| Restfehler = Unicode, Header, Spans | BERICHT (Gemini) | `ERRORS.md` leer, nicht geprüft |
| Tesseract-Floor 0,348 Host / 0,341 Container | GEMESSEN | `MEASUREMENTS.md`, `autoresearch/runs/c3_floor_in_container.txt` |

## 1. Upstream-Kandidaten (Orchestrierung)

Need: eine Schleife „Agent ändert Pipeline → deterministischer Scorer → behalten/verwerfen → Wissen teilen“.

| Kandidat | URL | Lizenz | Andock-Idee | Verdict |
|---|---|---|---|---|
| karpathy/autoresearch | https://github.com/karpathy/autoresearch | BERICHT: offen, nicht geprüft | `program.md` + eine editierbare Datei + `score_all.py` als feste Metrik, `results.tsv` | **Muster übernehmen** (1 Agent, Ratchet); kein Install nötig |
| Human-Agent-Society/CORAL | https://github.com/Human-Agent-Society/CORAL · arXiv 2604.01658 | Apache-2.0 (README) | `grader.entrypoint` → `score_all.py`; Worktree je Agent; `.coral/public` = Error-Registry; Runtime `opencode` | **Kandidat, falls Multi-Agent überhaupt begründet** — läuft nicht in Docker (README) |
| OpenEvolve | https://github.com/algorithmicsuperintelligence/openevolve | BERICHT: Lizenz nicht geprüft | `evaluator.py` → `score_all.py`, `EVOLVE-BLOCK` um Postprocessing | reject: Programm-Evolution, keine Isolation, passt schlecht auf Mehrstufen-Pipeline |
| AIDE (WecoAI) | https://github.com/WecoAI/aideml | BERICHT | 1-Agent-Baumsuche gegen Score-Funktion | Alternative zu karpathy, nicht geprüft |
| SkyDiscover / CodeEvolve / ShinkaEvolve | sky.cs.berkeley.edu/project/skydiscover · arXiv 2510.14150 · 2509.19349 | BERICHT | — | reject: Zielen auf offene Algorithmus-Probleme, Eigenangaben der Autoren |
| eigenes `compose.yaml` (3 Container) | `challenge/autoresearch/` | — | gebaut | **in Frage gestellt**: ≈ Teil-Neubau von CORAL, ohne Eval-Gate; Rechte nur Konvention |

Decision: offen bis Grill-Me (Q „Warum mehrere Agenten?“). Kein Install.

## 2. Adversarialer Befund je Entscheidungspunkt (8 DeepSeek-v4-pro-Berichte, konsolidiert)

Rohberichte: Scratchpad `ctx/out/1..8.md` (nicht im Repo).

| # | Bereich | Empfehlung | Kern |
|---|---|---|---|
| 1 | Orchestrierung | REJECT eigenes Setup | Teil-Neubau von CORAL; nie ein agentischer Score-Gewinn gemessen; 1-Agent-Loop reicht als Baseline |
| 2 | Statistik | MODIFY | gepaarter, stratifizierter Bootstrap, Tabelle als Einheit (nie QA-Frage), Δ ≥ Schwelle **und** KI-Untergrenze > 0, Multiplizität zählen |
| 3 | Error Registry | MODIFY | maschinell aus `evaluate.html_to_grid_cells` (Span-expandiertes Grid) ableiten, additiv, `score_all.py` unberührt; GriTS als Prior Art |
| 4 | Experimentdesign | MODIFY | dev einfrieren; Entscheidungen auf **frischem Seed** (Generator öffentlich ⇒ perfekter Hidden-Proxy); Ladder/Thresholdout als Prior Art; Font-Gap DejaVu (Container) vs Arial |
| 5 | OCR-Optimierung | MODIFY | Tesseract-Slot hat gemessene Decke ~0,66; Parameter-Tuning adressiert die Zeichenwand nicht |
| 6 | Modellwahl | REJECT Tesseract-Ziel | MinerU nur auf MLX belegt; **BERICHT: MinerU2.5-Gewichte AGPL-3.0**, PaddleOCR-VL Apache-2.0 (−0,009, nicht signifikant) |
| 7 | Docker/Ressourcen | REJECT 3×arm64-Container | parallelisiert keinen Engpass, kein CUDA, kein amd64; Timing nicht übertragbar |
| 8 | ADR/Promotion | MODIFY | Zahl entscheidet Promotion; Richter nur Auswahl der nächsten Hypothese + Vertrauen in Messbedingungen; `adr/` technisch read-only |

**Widersprüche zwischen den Berichten (aufgelöst):**

1. **Rauschen:** #2 schätzt dev-KI ±0,10 (HYPOTHESE, sd 0,25 angenommen). Eigene Messung auf MinerU-Tabellenwerten: ±0,02. Auflösung: Rauschen hängt von der Pipeline ab — nahe der Decke klein, bei Tesseract groß. Promotionsschwelle muss **pro Baseline gemessen**, nicht pauschal gesetzt werden.
2. **REJECT vs MODIFY** (#1, #7 vs #4, #8): einig, dass *Gegenstand* (Tesseract) falsch ist; uneinig, ob die Harness bleibt. Entscheidung gehört Samuel (Grill-Me).
3. **ADR-001-Basis:** #8 behauptet, ADR-001 hänge an MLX-Zahlen — teilweise falsch: TATR lief auf MPS, MinerU-Vergleichswert auf MLX. Beide nicht im Ziel-Docker.
4. **Lizenz MinerU:** nur #6 nennt AGPL; Flash-Check offen.

**Gemeinsamer Nenner aller 8:** der unbelegte, entscheidende Schritt ist nicht Orchestrierung, sondern *eine* VLM-Zahl im Ziel-Docker (amd64, CUDA, offline, ≤ 15 s).

## 2b. Synthetic-First — Prior Art (3 DeepSeek-v4-pro-Berichte `synth_1..3`, konsolidiert)

| Bereich | Prior Art (vom Agent gesehen) | Empfehlung |
|---|---|---|
| Domain Randomization | Tobin 2017 (sim2real); arXiv 2404.11100 (synthetische Tabellen) | **REJECT** Verteilung erweitern: DR überbrückt eine *unbekannte* Zielverteilung — hier ist sie bekannt und frei sampelbar. **KEEP** mehr frische Seeds. **MODIFY** Daten-Agent → Gap-Schließer/Auditor: Font-Audit, Eingabe-Überraschungen (PDF, Text um Tabelle, PROBLEM.md §8), Coverage-Nachweis |
| Property-Based / Metamorphic Testing | CheckList arXiv 2005.04118; Chen et al. 2018 doi 10.1145/3143561; Recht et al. arXiv 1806.00451 | **KEEP** Generator-GT als exaktes Orakel. **MODIFY** Testfall = `(git_sha, seed, index, tier, style)` einfrieren, GT einmal speichern. Metamorphe Relationen ohne neue Labels: Regenerieren byte-identisch; TEDS(T0) ≥ TEDS(T3) bei gleichem Spec; `1.234,56 ≡ 1,234.56`. **REJECT** unbegrenzt wachsende Suite als einzige Metrik |
| Adaptive Datenanalyse | Dwork et al. arXiv 1411.2664, 1506.02629; Blum & Hardt arXiv 1502.04585; Holm 1979 | **Thresholdout/Ladder nicht nötig**: frische Seeds ersetzen Wiederverwendung. Dev-Gate = beliebige frische Seeds; Promotion-Gate = einmal gesperrtes Set (n≈120, 30/Tier), je Kandidat **einmal** gelesen, gepaarter Bootstrap Δ vs. integrierter Stand, Holm bei gleichzeitigen Kandidaten |

**Repo-Befunde der Agenten (selbst nachgeprüft):**
- `generate_dataset.py:471`: `style = STYLES[i%3]`, `tier = TIERS[i%4]` — Tier/Stil hängen am Index, nicht am RNG → Stratifizierung Tier×Stil ist exakt planbar.
- Pools klein (Labels, 4–7 Spalten, 6–12 Zeilen) → große Suite enumeriert den Support; Falsifikation: Abfall auf frischem Seed.

**Widerspruch zwischen den Agenten, aufgelöst:** synth_1/synth_3 vermuten (HYPOTHESE), das Hidden-Set werde auf Linux in DejaVu gerendert. **Widerlegt durch README:155** („the dev and hidden sets are rendered with Arial“). Die Font-Lücke liegt also nur auf *unserer* Seite (Container + DejaVu).

**Gemeinsamer Nenner:** Synthetic-First behalten, aber **ohne** Verteilungs-Erweiterung. Der Daten-Agent erzeugt keinen Fortschritt, sondern sichert den Maßstab (Font, Coverage, Eingabe-Überraschungen).

## 3. Grill-Log

| # | Frage | Antwort Samuel | Flash-Faktencheck | Folge für den Plan |
|---|---|---|---|---|
| Q1 | Was optimieren wir? (a) Score · (b) Tesseract-Pipeline · (c) Generalisierung · (d) Autoresearch-Prozess | „Ich will Pipeline für mich, aber wir müssen c bedenken.“ → persönliches Ziel: eigene Pipeline; Nebenbedingung: Generalisierung | flash_1 (deepseek-v4.1-flash): dev→val96 Δ −0,0038 (GEMESSEN) ⇒ Seed-Gap desselben Generators klein; Literatur-Gap betrifft Fremd-Datensätze (arXiv 2303.00716). MinerU2.5-Gewichte `license: agpl-3.0` (HF-Card, BERICHT des Flash), PaddleOCR-VL Apache-2.0 | „Pipeline“ und „bedenken“ noch undefiniert → Q2. Generalisierung messen = val96/frischer Seed, nicht dev |
| Q2 | Welche Pipeline ist „deine“, was wird abgegeben? (i) klassisch · (ii) VLM + eigene Schichten · (iii) beides getrennt | „Je kleiner das Modell desto besser (Inferenz wichtig), auch ohne CUDA. Also Tesseract + was auch immer. VLM wenn dann nur dense oder sparse.“ → Tendenz (i), CPU-fähig; kleines VLM optional | läuft (flash_2) | „klein“ undefiniert; CPU-only ist strenger als die offizielle Zielmaschine (RTX 4070) → Q3 |
| Q3 | Was heißt „klein“? Eine harte Grenze: (a) s/Tabelle · (b) RAM · (c) Params · (d) Image | „(a), unter 2 s pro Tabelle auf meinem Mac“ (Apple M3 Max, 16 Kerne, 48 GB — GEMESSEN via sysctl) | läuft (flash_3) | Einzige gemessene VLM-Zeile < 2 s: PaddleOCR-VL 1,51 s **unter MLX = Apple-GPU**. MinerU 2,56 s fällt raus. Widerspruch zu „ohne CUDA = CPU?“ → Q4 |
| Q4 | 2-s-Grenze für reine CPU oder Apple-GPU? Warum „ohne CUDA“? | „(b) Metal erlaubt, ohne NVIDIA; Lerngrund. Veranstalter testet auf seiner Hardware; reale Tesseract-Implementierung kann auf CPU laufen; ich habe keine CUDA-Architektur → Referenzdaten nur approximiert, nicht änderbar.“ | läuft (flash_4) | **Akzeptiertes Risiko:** Mac/MLX = Proxy, offizielles Gate = 15 s auf RTX. Budget „< 2 s Mac/Metal“ ist persönliche Effizienzgrenze, nicht Challenge-Grenze. PaddleOCR-VL (1,51 s, 0,957) liegt im eigenen Budget → Q5 |

Nachtrag flash_3 (zu Q3): 2-s-Gate ist ohne festgelegte Messmethode nicht reproduzierbar (dasselbe MinerU: 2,6 s dev vs 2,3 s val96, GEMESSEN); M3-Max-GPU vs RTX 4070 Laptop korreliert schwach und quantisierungsabhängig (BERICHT). Folge: 2 s als **internes Iterationsziel** führen, offizielles Gate bleibt 15 s; Messmethode fixieren (Batch 1, Warmup ausgeschlossen, p50/p90).
Nachtrag flash_4 (zu Q4): MLX-8bit ≠ bf16 bitgleich, Abweichung aber in Größenordnung des Eigen-Nichtdeterminismus (BERICHT, HF-Card jmbarrancoidener/PaddleOCR-VL-1.6-mlx-8bit); Tesseract arm64↔x86_64 ~1 Zeichen/4000 (tesseract#3812). **Größeres Risiko:** `pipeline/README.md` — VLM-Inferenz läuft als Host-MLX-Server per HTTP; im offiziellen `--network none`-Container existiert dieser Host nicht. Billigster Check: `docker buildx --platform linux/amd64`, CPU-Lauf ohne GPU, Floor ≈ 1 min.

Nachtrag flash_2 (zu Q2): auf reiner CPU besteht kein geprüftes VLM Score **und** Zeit (BERICHT: PaddleOCR-VL ~33 s/Seite CPU, MinerU ~47 s/Seite llama.cpp); PP-OCRv5 mobile ~0,8 s/Seite CPU als Tesseract-Alternative; MoE muss alle Experten resident halten (HYPOTHESE für Doc-VLMs, kein Messwert).

### Update Samuel (2026-11-20, mitten im Grill-Me) — ersetzt die Zielaussage aus Q1

**Entscheidung D1 (Forschungsziel):** Nachweis, dass ein agentisches Autoresearch-System eine *bestehende* OCR-Pipeline systematisch und reproduzierbar verbessert — Ziel (d), nicht primär der Hackathon-Score. Bestehende Frameworks vor Eigenbau. Richtung **A (Tesseract)** und **B (MinerU)** werden nicht vermischt.
**Entscheidung D2 (Plattform):** Mac M3 Max + Metal ist Referenz; offizielle RTX-Bewertung nur approximiert. Akzeptiertes Risiko.
**Neue Idee:** Synthetic-First — Agenten optimieren auf generierten Daten, ein Daten-Agent erweitert die Verteilung, dev-24 nur selten, Freigabe getrennt von Datengenerierung. Prior-Art-Recherche: 3 DeepSeek-v4-pro-Läufe (`synth_1..3`), laufen.

**Widersprüche, die ich im Update sehe (zu klären):**

1. **Die Zielverteilung ist bekannt.** README: „The hidden set is generated with the unchanged code in this repository“, „Same distribution as the dev set“, Arial. Die Prämisse „wir wissen nicht, ob unsere synthetische Verteilung die Evaluationsverteilung repräsentiert“ stimmt für *frische Seeds des unveränderten Generators* nicht — die *sind* die Zielverteilung. Ein Daten-Agent, der die Verteilung erweitert, entfernt sich davon.
2. **Font-Lücke:** Der Autoresearch-Container installiert `fonts-dejavu-core`; ohne `TABLESALT_FONT` erzeugt er DejaVu-Tabellen ≠ Arial-Zielverteilung.
3. **Daten-Agent ändert den Maßstab:** Wenn neue synthetische Tabellen in die Regressionssuite gehen, verschiebt der Daten-Agent das Freigabekriterium der anderen — kollidiert mit „Agenten dürfen ihre Freigabekriterien nicht verändern“.
4. **Nachweis ohne Kontrollbedingung:** „Mehrere isolierte Agenten verbessern reproduzierbar“ ist erst belegt, wenn es gegen eine Kontrolle (z. B. 1 Agent bei gleichem Budget) verglichen wird. Jede Verbesserung gegenüber 0,348 ist sonst trivial → **Q5**.

| Q5 | Kontrollbedingung: (a) keine Agenten · (b) 1 vs N Agenten, gleiches Budget · (c) Agenten vs Samuel seriell | „B. C packe ich heute nicht, A ist zu dumm.“ | flash_5: CORAL-Ablation = 4 Agenten (geteiltes Gedächtnis) vs **best-of-4 unabhängige Einzelläufe**, gleiche Wall-Clock, 4 Trials (arXiv 2604.01658, BERICHT). Run-to-Run-Varianz hoch: MLE-bench ≥3 Seeds, AIRA ≥10 (besser 20) Seeds/Task (arXiv 2507.02554). OpenEvolve-Budget = Iterationen, karpathy = 5 min fest | **Entscheidung D3:** Nachweis = 1 Agent vs N Agenten bei gleichem Budget. (c) aus Zeitgründen verworfen, nicht aus Prinzip. **Offen:** Budgeteinheit nicht genannt → Q6 |
| Q6 | Budgeteinheit: Scorer-Aufrufe · Tokens · Wall-Clock? | „Scorer-Aufrufe primär — Qualität der Hypothesensuche bei gleicher Zahl Experimente. Tokens und Wall-Clock zusätzlich erfassen (Ressourcenverbrauch, Parallelisierungsvorteil).“ | läuft (flash_7) | **Entscheidung D4:** Budget = Scorer-Aufrufe; Tokens + Wall-Clock als Sekundärmetriken. **Offen:** was zählt als ein Aufruf, und wie wird das Budget erzwungen? Im Repo ist `score_all.py` + `data/dev` in jedem Container frei aufrufbar (`/repo` read-only, aber ausführbar) → Q7 |
| Einwurf | Samuel: 3 Tabellen repariert, 1 korrekte beschädigt, Score steigt — ablehnen (null Regression) oder annehmen (Netto)? | Gegenfrage an Claude | flash_6: Negative-Flip-Rate als eigenes Maß (Yan et al., arXiv 2011.09161); Compatibility-Score (Bansal et al. AAAI 2019); exakter Sign-/McNemar-Test 3:1 → p = 5/16 = 0,31. Vorschlag: nur diskordante Tabellen mit Totband ε zählen, Netto-ΔS > 0, Sign-Test p < 0,05, Regressionsbudget + kein Tier-Absturz > 0,02. Eigene Rechnung: mit genau 1 Verlust braucht es **≥ 7 Gewinne** (8 diskordante, p = 9/256 = 0,035) | Claude-Position (Empfehlung, nicht entschieden): **Netto-Gate mit begrenzter, protokollierter Regression**, kein Zero-Regression-Gate. Begründung: Interaktionseffekte sind im Repo gemessen (naive Deskew: T3 ↑, T2 −0,21, TATR_RESEARCH.md); Null-Regression blockiert fast jede Strukturänderung. Bedingungen: Δ-KI-Untergrenze > 0 auf Promotion-Set, kein Tier verliert > δ, jede neu kaputte Tabelle → Error Registry als nächste Hypothese. „Nachweislich“ bei 3:1 auf wenigen Tabellen = Sign-Test p ≈ 0,31 → **nicht** nachweislich. Entscheidung offen bis nach Q6 |
