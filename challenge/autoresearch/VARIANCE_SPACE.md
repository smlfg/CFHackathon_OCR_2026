# Variance Space — tesseract-pipeline (`cd54a0c`), Phase 1

Quelle: `tablesalt/config.py` + Verwendungsstellen (grep `cfg.<name>`). Nur real implementierte Parameter.
Wertebereich = sinnvoller Prüfbereich (ENTSCHEIDUNG Forschungsleitung), nicht im Code erzwungen.
„Abh.“ = liest/verändert das Ergebnis welcher anderen Stufe.

## A. Preprocessing (`preprocess.py`, Agent A)

| Parameter | Default | Prüfbereich | Wirkt auf | Abh. |
|---|---|---|---|---|
| `bg_kernel` | 31 px | 15–61 | Beleuchtungsschätzung (Closing) | → Binarisierung, alle Folgestufen |
| `bin_thresh_min/max` | 120/200 | 100–140 / 180–220 | Otsu-Klammer | → Blobs, Linien, `text_height` h |
| `speck_area` | 5 px | 0–12 | Rausch-Entfernung | ↔ Minus-/Punkt-Erkennung (kleine Blobs!) |
| `deskew_max_deg` / Schritte | 5° / .25 / .05 | 4–6° / – / .02–.1 | Rotationsschätzung | → Zeilen-Clustering |
| `rectify_inlier_px` | 0.30 h | 0.2–0.5 | Homographie-Fit | → Spaltengrenzen (T3) |
| `rectify_min_rows` | 5 | 3–8 | wann Perspektivkorrektur greift | ↔ kleine Tabellen |

Wichtig: OCR liest aus `prep.gray` (nicht binär). Preprocessing wirkt auf OCR nur über Geometrie
(Rotation/Homographie) und Blob-Boxen — Binarisierungsparameter ändern OCR-Text nicht direkt.

## B. Struktur (`structure.py`, `spans.py`, Agent C)

| Parameter | Default | Prüfbereich | Wirkt auf | Abh. |
|---|---|---|---|---|
| `blob_join_x` | 0.85 h | 0.7–1.0 (0.65 = belegt schlechter) | Wörter→Zellblob | ↔ OCR-Crop-Inhalt |
| `blob_join_y` | 3 px | 2–5 | i-Punkte/Umlaute | → Texthöhe |
| `blob_min_ink` / `blob_min_width` | 10 / 0.45 h | 6–14 / 0.35–0.6 | was als Text zählt | ↔ Gedankenstrich/Minus |
| `row_split` | 0.55 h | 0.45–0.7 | Zeilen-Clustering | ↔ Deskew-Rest |
| `col_min_gap`, `col_cover_frac` | 0.9 h, 0.2 | 0.7–1.2, 0.1–0.3 | Spaltengrenzen (Lücken) | ↔ Colspans |
| `edge_tol/support/min_width` | 0.3/.35/2.4 | ±30 % | rechtsbündige Spaltenkanten | ↔ Zahlenspalten |
| `hline_len`, `vline_len`, `hrule_min_len`, `line_gap_close` | 2.6/2.2/12/0.6 h | ±25 % | Linien, Stil grid/hlines | → `remove_lines` → Blobs |
| `vline_min_count/cover` | 2 / 0.5 | 1–3 / .4–.7 | Stil-Klassifikation | → Spaltenquelle |
| `stub_mid_tol`, `cross_px`, `em_dash_min_w` | .3 / .25 h / 1.05 h | ±30 % | Rowspan-Stub, Colspan, Merge-Dashes | ↔ Postprocess `_merged_text` |
| `min_cols/max_cols` | 4/7 | fix (Generator) | Plausibilität → Fallback | – |

## C. OCR (`ocr.py`, Agent B)

| Parameter | Default | Prüfbereich | Wirkt auf | Abh. |
|---|---|---|---|---|
| `ocr_cap_height` | 40 px | 32–56 | Upscaling der Crops | ↔ Median, Laufzeit |
| `ocr_pad` | 12 px | 6–20 | Rand | – |
| `ocr_margin` | 1 px (je Variante) | 0–4 | Crop-Rand | ↔ Lininen-Maske `rules_mask` |
| `ocr_median` | 3 (je Variante) | 0/3/5 | Speck-Filter nach Skalierung | ↔ T3-Rauschen vs. Strichstärke `1`/`4` |
| `tess_psm` | 7 | 7/8/13 | Layout-Modus | 13 nur als Rescue (verliert führende `5`) |
| `ocr_variants` | `1:3:7,3:0:7,2:0:7` | 1–5 Varianten | Lesungen je Blob | → Digit-Vote in `choose_reads`; Laufzeit linear |
| `rescue_variant` | `3:0:13` | – | leere Lesungen | – |
| `second_pass` + `num_whitelist` | aus | an/aus | Whitelist-Lesung Zahlen | dokumentiert ±0 |
| (nicht parametrisiert) Binarisierung des Crops, OEM, `tessedit` Optionen, Confidence-Nutzung | – | Hypothesenraum B | | |

## D. Postprocessing (`postprocess.py`, Agent C)

| Element | Typ | Wirkt auf | Abh. |
|---|---|---|---|
| `parse` / `detect_format` / `render` | Regeln | Zahlenformat je Tabelle (de/en, Tausender, Dezimalen) | ↔ OCR-Varianten (Vote) |
| `plausible` | Regel | verwirft Lesungen, die nicht zum Tabellenformat passen | Hebel gegen `1→4`? nur Format, nicht Wert |
| `choose_reads` | Vote | wählt Lesung je Rolle / Ziffernposition | **Hauptnaht B↔D** |
| Minus: `neg_hint` (Geometrie `_has_leading_minus`) | Regel | Vorzeichen | ↔ `speck_area`, `blob_min_width` |
| Lexikon `label_min_score`, `row_label_min_score`, `group_min_score`, `pool_min_share` | rapidfuzz | Header, Zeilenlabels (QA!) | Generator-Pools |
| `_merged_text`, `_special` | Regeln | n/a, —, Merge-Zellen | ↔ `em_dash_min_w` |
| Einheiten (`unit_of`) | Regel | `ms`, `€`, `%` Suffix | Registry: Einheit verloren |

## Kopplungen (wofür Interaktionsexperimente nötig sind)
1. **B×D (Varianten × Vote):** Jede neue OCR-Variante ändert die Vote-Mehrheit. Nur gemeinsam bewerten.
2. **A×C (Geometrie × Zeilen/Spalten):** Deskew/Homographie verschiebt Blobs → `row_split`, `edge_*`.
3. **A×B (`speck_area` × Minus):** Despeckle kann das Minus-Zeichen entfernen, das `neg_hint` braucht.
4. **B×C (`blob_join_x` × Crop):** Crop-Inhalt hängt an der Blob-Bildung.

## Priorisierte Experimente (statt kartesisch)
Registry (open set r3000, 23 Zellfehler): 21/23 T3, 23/23 „text“-Klasse, fast alle **eine Ziffer**
(`1→4` ×9, führende Ziffer fehlt ×3, Minus fehlt ×1, Einheit fehlt ×1). Struktur ist kein Engpass.

| # | Typ | Experiment | Achse | Warum |
|---|---|---|---|---|
| E1 | Ablation | 3 Lesungen → 1 (`1:3:7`) | B | Beitrag Digit-Vote isolieren |
| E2 | Ablation | Perspektivkorrektur aus (`rectify_min_rows`=999) | A | Beitrag Homographie (T3) |
| E3 | Ablation | Lexikon-Snapping aus (`label_min_score`=101) | D | Beitrag QA-relevanter Labels |
| E4 | Ablation | `ocr_median` überall 0 | B | Median vs. `1→4`-Verwechslung |
| E5–E16 | Kandidaten | je Agent ≤4, aus Hypothesen | A/B/C | Pilotbudget 12 |
