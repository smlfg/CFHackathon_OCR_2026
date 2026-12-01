# Linie A Pilot — Abbruchbericht (2026-11-21, Mission M-20261121T180824-58146e06)

Status: **ABGEBROCHEN** auf Owner-Anweisung. Agentenlauf nicht durchgeführt (alle LLM-Kontingente leer).
Alle Zahlen GEMESSEN, gepaart auf identischen Bildern, Belege unter `runs/`.

## Ergebnisse
| | Befund |
|---|---|
| Baseline reproduziert | val200 0,9957 (dok. 0,9963), dev24 0,9998 (dok. 0,9971); 9 frische Seeds 0,9940–0,9985 |
| Rauschboden | Pipeline deterministisch; gepaarter MDE 0,0013 (n=96) / 0,0012 (n=120); ungepaart 0,0045 |
| Ablation Lexikon aus | synthetisch **−0,032** (4/4 Seeds) · OOD OCRBench-v2 **+0,0067** (5 besser, 0 schlechter) |
| Ablation Perspektive aus | −0,016 (sd 0,012, datensatzabhängig) · OOD −0,0005 |
| Ablation 3-Read-Vote aus | −0,0012 (stabil) · OOD ±0 |
| Ablation Median aus | −0,0009 · OOD −0,0011 |
| Kandidaten OCR (K1–K4: 4/5 Reads, psm 8, margin 0) | alle |Δ| < MDE auf R1/R2, CI schließt 0 ein → **kein robuster Effekt**; K2 (5 Reads) +0,0008/+0,0001/OOD +0,0025 = schwächster Hinweis |
| OOD-Baseline | TEDS 0,4774 (= Gemini-Wert, unabhängig reproduziert) |

## Antwort auf die Leitfrage
- Auf Generator-Seeds ist die Pipeline ausgereizt: Rest-Headroom 0,002–0,006, Tesseract-Konfiguration bewegt nur Rauschen.
- **Das Lexikon ist die einzige Komponente mit großem Effekt, und das Vorzeichen kippt außerhalb der Generator-Verteilung.** Robust über Seeds ≠ robust auf Hidden. Passt zum berichteten Hidden-Einbruch (TEDS 0,882 / QA 0,759, BERICHT aus Gemini-Session).

## Prozess-Befunde
- CORAL-Isolation auf Host unzureichend: `.coral/private` per relativem `cd` lesbar; `command` im Binding wird ignoriert. Behoben mit `sandbox-exec`-PATH-Shim (`sandbox/`), Test 3 bestanden.
- Agentenbudget verbrannt durch Erkundung ohne lokalen Messweg (Lauf 1). `quick_eval.py` im Seed behebt das — für einen späteren Lauf.
- Exponierte Seeds (nur Testagenten): 3101, 3102, 3201, 3202. Unverbraucht: 3301, 3302 (nur von Claude gemessen), 3103, 3104, lab_promo, lab_repl_1.

## Nicht erledigt
c3 (drei Agentenachsen aktiv) — blockiert durch LLM-Kontingente. Keine Promotion, nichts integriert, nichts committet.
