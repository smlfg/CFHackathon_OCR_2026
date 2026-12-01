# Audit B — Technik und Wissenschaft

**Autor:** Lead-Orchestrator (selbst) · **Datum:** 2026-11-22
**Quellen:** `challenge/MEASUREMENTS.md`, `docs/RESULTS.md` + `eval/real/` (Branch `grokbot-abgabe`), `challenge/ERRORS.md`, `challenge/autoresearch/{LAB,PILOT_REPORT,VARIANCE_SPACE}.md`, `runs/`, `score_all.py`/`evaluate.py`/`eval_qa.py`.

---

## 1. Die Zahlentafel (alles gemessen, sofern nicht markiert)

| Linie | Set | Wert | Status |
|---|---|---:|---|
| Tesseract-Floor (Organizer) | dev 24 | 0.348 | verifiziert, offiziell |
| Tesseract-Floor, Container 5.5.0 | dev 24 | 0.341 | verifiziert |
| Tesseract-Pipeline `tablesalt/` M1–M7 | dev 24 | 0.9971 | verifiziert, offline im Container |
| Tesseract-Pipeline `tablesalt/` | fresh96 (unseen) | 0.9931 | verifiziert |
| **real** SciTSR-PD / FinTabNet / ICDAR-2013 / PubTabNet | n=30 je | **0.517 / 0.470 / 0.319 / 0.259** | verifiziert 2026-11-22 |
| real cTDaR (nur Struktur, TEDS-S) | n=18 | 0.2458 | verifiziert, Lizenz: nicht weiterverteilt |
| MinerU2.5 1.2B roh (MLX) | dev / val96 | 0.9659 / 0.9621 | verifiziert, **nicht containerfähig** |
| MinerU2.5 + P0..P5 | dev / val96 | 0.9862 / 0.9808 | verifiziert, kontaminiert (siehe §3) |
| TATR + Tesseract | dev / val96 | 0.6608 / 0.6173 | verifiziert |
| TATR + Tesseract, neu gerendertes dev | dev | 0.6989 | verifiziert (Render-Lücke) |
| PaddleOCR-VL 0.9B (als „paddle" registriert) | dev | 0.957 | verifiziert |
| Docling | dev | 0.8132 | verifiziert (`ranking.json`) |
| Hidden-Set | ~96 | **TEDS 0.882, QA 0.759** | **BERICHTET** (Gemini-Session), nicht reproduziert |
| OOD-Baseline OCRBench-v2 | 24 | 0.4774 | verifiziert, unabhängig reproduziert |

## 2. Was die Messinstrumente selbst sagen

- **Null-Experiment** (`runs/null/`): Pipeline deterministisch (0/96 byte-verschieden), gepaarte
  SE 0.00054 → **MDE 0.0013** (n=96) bzw. 0.0012 (n=120); ungepaart 0.0045.
- **Relevanzschwelle** selbst gesetzt: ΔFINAL ≥ 0.005 (`LAB.md` §5).
- **Render-Lücke:** gleicher Seed, andere Pillow/FreeType → 2 px Unterschied → **Δ 0.038**,
  also ~7,6× der Relevanzschwelle. Absolute Zahlen sind nur paarweise auf identischen Bildern sauber.
- **Winner's Curse:** nms/denoise auf dev gewählt → val96 0.6173 statt 0.6608 (−0.044).
- **Lexikon-Ablation:** synthetisch **−0.032** (4/4 Seeds) · OOD **+0.0067** (5 besser, 0 schlechter).
- **Router-Experiment:** beste Tree +0.00032, KI95 [−0.00013, 0.00114] enthält 0; Oracle-Decke
  0.00132 (in) / 0.00379 (OOD) — beide unter/um die Schwelle.

## 3. Validität: wo die Verallgemeinerung bricht

1. **`dev` und `val96` sind kontaminiert.** `postprocess.py` wurde gegen alle 120 Tabellen
   entwickelt und mit „0/120 GT harmed" geprüft. Damit ist keines der beiden Sets ein Holdout —
   beide sind Plausibilitätsanker (`LAB.md` §1, `events.ts` „contamination-found").
2. **Der Datensatz kommt aus einem Generator** (`generate_dataset.py`), der Hidden-Set ebenso.
   Der scored Raum ist damit eine geschlossene Welt: 20 px Schrift, rechtsbündige Zahlen,
   feste Wortlisten, ein Zahlenformat pro Tabelle.
3. **Auf echten Daten kollabiert beides:** TEDS-S nur 0.45–0.65 (Struktur schon falsch),
   Cell-F1 0.07–0.18 (Text exakt + Position exakt). Die Komponenten, die synthetisch
   0.9971 liefern, sind Generator-spezifisch (ADR-005/006/009).
4. **Sampling der Real-Eval ist nicht zufällig** (erste „akzeptablen" Tabellen ≤16 Zeilen/≤10
   Spalten) — die härtesten Tabellen fehlen. Die 0.26–0.52 sind daher eine *Obergrenze*.
5. **Hidden-Zahl ist nicht verifiziert.** 0.882/0.759 stammt aus einer anderen Session; das Repo
   markiert sie selbst als `reported`. Zu groß ist die Diskrepanz, um sie zu interpretieren, ohne
   zu welchem Artefakt sie gehört.

## 4. Was wissenschaftlich wirklich passiert ist

- Eine **negative Antwort** mit korrektem Design: Der Router hat die Obergrenze (Oracle) vor dem
  Lernen gemessen und danach gelernt, dass die Obergrenze 0.0013 beträgt — die Architektur konnte
  nicht tragfähig sein. Das ist kein Fehlschlag, sondern die richtige Reihenfolge.
- Eine **Generalisierungsdiagnose** mit Vorzeichenwechsel pro Komponente (Lexikon, Perspektive),
  in-distribution vs. OOD getrennt.
- Ein **Selbstkorrürium** (Kontamination), das als zentraler Fund in die Doku aufgenommen wurde.
- Eine **externe Real-Eval**, die den eigenen Score aktiv widerlegt — und als offenes Ziel
  (≥0.99 auf 5 realen Sets) formuliert, statt die synthetische 0.9971 zu verkaufen.

## 5. Offene wissenschaftliche Fragen

1. Gehört die Hidden-Zahl 0.882/0.759 zum CPU-Artefakt (0.9971) oder zum CUDA-TATR-Artefakt
   (0.7124)? Ohne diese Zuordnung ist der Hidden-Einbruch nicht interpretierbar.
2. Wie viel der Real-Eval-Kollaps liegt an Struktur vs. Text, wenn man die Tabellengröße als
   Kovariable kontrolliert? (TEDS-S 0.45–0.65 deutet auf Struktur, ist aber nicht geschachtelt.)
3. Welche der 17 ADRs überleben eine Replikation auf einem *nicht* generierten Datensatz?
   (Lexikon, Zahlenformat und „ein Format pro Tabelle" sind es nicht.)
4. Ist die Sampling-Begrenzung der Real-Eval quantifizierbar (nur kleine Tabellen)?
