---
status: draft
author: Samuel Fleig
created: 2026-11-24
source: CFHackathon_OCR_2026 / lerrai TableSalt OCR Challenge, Campus Founders Batch #9
note: |
  LinkedIn-Post, manuell zu veröffentlichen. Belege stehen in challenge/MEASUREMENTS.md,
  challenge/DECISIONS.md, metrics/LEADERBOARD.md und auf
  https://www.human-agent-interface.com/samuel/hackathons/tablesalt-ocr/
  Alle FINAL-Werte: offizieller Scorer, dev-Split.
---

Tesseract erkennt Zeichen. Es weiß nicht, welche Zahl zu welcher Zeile gehört.

Freitag bis Sonntag war ich beim Campus Founders Hackathon im GRAVITY Heilbronn, Batch #9, bei der lerrai TableSalt OCR Challenge. Drei Tage, eine Aufgabe: Tabellen so auslesen, dass ein LLM sie sinnvoll konsumieren kann. Das klingt nach OCR. Es ist kein OCR-Problem.

Ich habe am Anfang genau das Falsche gemacht, was man macht: ein Board gebaut, Modelle laufen lassen, die Zahl genommen. Tesseract als Boden bei 0.3424 FINAL. PP-Structure aus PaddleOCR 3.7 bei 0.6083. Dann Table Transformer plus Tesseract pro Zelle bei 0.6608 — und damit war ich über dem kompletten Toolkit-Stack, aber unter der Hälfte dessen, was ein 1.2B-Parameter-VLM später erreicht hat.

Der Moment, der alles entschied, war ein Oracle-Experiment. Gleiches Grid, zweimal gefüllt: einmal mit Ground-Truth-Text, einmal mit Tesseract-Text. 0.9365 gegen 0.7289 TEDS. Bei 23 von 24 Tabellen lag die Struktur exakt richtig. Das Problem war nie das Raster — es war jedes einzelne falsche Zeichen, jeder Bindestrich, jeder falsche Zahlentrenner. Table Transformer mit perfektem Text lag unter der Struktur, die MinerU2.5 1.2B mit echtem Text von sich aus erreichte. Also wurde TATR kein Ersatz, sondern Validator.

Danach kam der Teil, den ich nicht erwartet hatte: die letzten zwei Punkte waren kein Modell. Sechs deterministische Regeln, jede gegen genau eine benannte Fehlerklasse, jede auf Bild-Evidenz statt auf Dataset-Vokabular. Unicode-Dash-Normalisierung allein war 61 Prozent des Gewinns. Null von 120 Ground-Truth-Zellen beschädigt. Der VLM war 1.2B groß und brauchte trotzdem Regeln, die man per Hand schreibt.

Was ich mitnehme, ist unangenehmer als eine Erkenntnis über Benchmarks: die Reihenfolge, in der man Werkzeuge ausprobiert, sagt nichts über die Reihenfolge, in der sie taugen. TATR schlug beide Toolkits und wurde am Ende trotzdem nicht das Hauptmodell. Ein Dev-Set mit 24 Tabellen schmeichelt jedem — dieselbe Konfiguration verlor 0.044 Punkte auf einem 96-Tabellen-Split, mit den auf dev getunten Parametern.

Sonntagmittag war der Hackathon vorbei, ab Montag ging es in meine reMarkable-OCR-Pipeline: Handschrift vom reMarkable, nach LaTeX, mit einer Kohärenz-Schicht, die eine Verwechslung nur tauscht, wenn die Rechnung stimmt. Dieselbe Frage, anderes Medium: Ist der Fehler im Erkennen oder im Verstehen? Wenn ich das nicht trennen kann, trainiere ich das Falsche.

Repo: https://github.com/smlfg/CFHackathon_OCR_2026
reMarkable-OCR: https://github.com/smlfg/MinimalreMarkableOCRPipeline
Dokumentation mit allen Messungen: https://www.human-agent-interface.com/samuel/hackathons/tablesalt-ocr/

#OCR #TableStructure #VLM #MachineLearning #reMarkable

---

## LinkedIn-Mentions (Entity-IDs, 2026-11-24)

| Text | Entity-ID | LinkedIn-Typ |
|---|---|---|
| Campus | 76133935 | Firma · Hochschulen und Universitäten |
| GRAVITY | 75051840 | Firma · Campus Founders GRAVITY |
| lerrai | 105483660 | Firma · Softwareentwicklung |
| Tesseract | 115991693 | Firma · Softwareentwicklung |

**Nicht die Tesseract School:** `linkedin.com/company/tesseract` ist eine Grundschule
in Paradise Valley, AZ. Die erwähnte Entity-ID 115991693 ist eine eigene Firma
mit Kategorie „Softwareentwicklung“.

**Hinweis Tesseract-Herkunft:** Tesseract OCR wurde ursprünglich von Hewlett-Packard
entwickelt (1985–1994) und seit 2006 von Google unter Apache-2.0 weiterentwickelt.
Es gibt keine Firma namens „Tesseract“, die OCR herstellt — der Mention ist eine
Namensgleichheit. Bei Rückfragen im Post: „Tesseract (Hewlett-Packard, heute Google)“.
