# Parking

Ideen ohne Zahl. Hier landet alles, was sich gut anfühlt, aber keine Fehlerklasse aus
[ERRORS.md](ERRORS.md) fixt und keine Zahl auf `val96` bewegt. Nichts davon wird vor der Abgabe
umgesetzt.

Format: `- <Datum> — <Idee> — <welche Zahl fehlt, um sie zu rechtfertigen>`

- 2026-11-21 — Ordner `baselines/` aufräumen, `scripts/` konsolidieren — keine; reine Hygiene,
  kostet Zeit im Feature-Freeze.
- 2026-11-21 — Mehr Tabellen-Datensätze (train/val/…) definieren — keine; Idee ist gerade erstellt.
  Definition: neue Datensätze `data/train`, `data/val` … aus dem UNCHANGED `generate_dataset.py`:
  Layout pro Tabelle `table_NNN/`: `image.png|jpg` (PNG nur T0, sonst JPEG) + `gt/cells.json` (alle
  Zellen `{text, r, c, rs, cs}` incl. leere, top-left-Position, Spannen), `gt/table.html` (rowspan/colspan),
  `gt/table.md` (nur ohne Spannen), `gt/qa.json` (≈5 lookup+aggregate) + `manifest.json` (id, image, style,
  tier, has_spans, n_rows, n_cols, n_qa). Verteilung: styles grid/hlines/borderless; T0–T3; T2+T3-dominiert;
  4–7 Spalten (erste Stub-Spalte), 6–12 Zeilen, 1–2 Header-Zeilen, gelegentliche Body-Merges, leere Zellen,
  Units (`% € kg ms`), ein Number-Format pro Tabelle (en/de/int); englische+deutsche Labels. Erzeugung:
  `python generate_dataset.py --out data/train --n 5000 --seed 1`. data/dev ist der feste Maßstab,
  scoring unverändert. Traps-Option: PDF-Inputs + Text-um-Tabelle (§8/§9 offen) in einem Val-Satz.
  Runner: scripts/gen_new_datasets.sh. Beleg: gescorte Läufe mit Zahl in MEASUREMENTS.md.
- 2026-11-21 — 10 reale Tabellen-Datensätze definieren: PubTabNet, PubTables-1M, FinTabNet, WTW,
  SciTSR, TableBank, DocBank, TableVerse, SciTables, SciTableQA — keine: Idee/Spezifikation ist
  gerade erstellt; data/dev bleibt der feste Maßstab, keine Builds. Definition:
  - Ablage per Datensatz `data/real/<name>/`: `manifest.json` (id, image, style="real", tier="real",
    source, license) + `table_NNN/image.jpg|png` (echtes Bild) + `gt/table.html` (rowspan/colspan)
    + `gt/cells.json` (alle Zellen `{text, r, c, rs, cs}`, leere inkl.) + `gt/qa.json` optional
    (echte Mengen haben keine QA — hand-autorisiert oder weggelassen; score_all nutzt data/dev).
  - PubTabNet — Zhong/ShafieiBavani/Jimeno Yepes, *Image-based table recognition: data, model, and
    evaluation* (ECCV 2020, arXiv:1911.10683). 568k+ echte Bilder (PMC Open Access) + HTML.
    Bezug: ajimeno/PubTabNet (HF), github.com/ibm-aur-nlp/PubTabNet. License: CDLA-sharing-1.0.
  - PubTables-1M — Smock/Pesala/Abraham, *PubTables-1M: Towards Comprehensive Table Extraction from
    Unstructured Documents* (CVPR 2022, arXiv:2110.00061). ~1M Tabellen aus wiss. Arbeiten, TATR
    Annotation + HTML. Bezug: bsmock/pubtables-1m (HF). License: CDLA-permissive-2.0.
  - FinTabNet — Zheng et al., *GTE: A Framework for Joint Table Identification and Cell Structure
    Recognition* (WACV 2021, arXiv:2005.00589). Finanztabellen. Bezug: bsmock/FinTabNet.c (HF),
    IBM DAX, ModelScope Leon1207/FinTabNet. License: CDLA-permissive-2.0.
  - WTW — Long et al., *Parsing Table Structures in the Wild* (ICCV 2021, arXiv:2109.02199). 14,581
    echte Bilder (Fotos/Scans/Web; geneigt, gebogen, überlagert, mehrfarbig, ...) + XML-GT
    (Zellenbbox, Start/End-Zeile/Spalte). Bezug: github.com/wangwen-whu/WTW-Dataset;
    Download: Tianchi dataId=108587 (Alibaba). License: unbekannt.
  - SciTSR — Academic-Hammer, *SciTSR: A large-scale table structure recognition dataset for
    scientific tables*. 15,000 Tabellen (12k train / 3k test; SciTSR-COMP 2,885/716) aus LaTeX.
    Bezug: github.com/Academic-Hammer/SciTSR, saeed11b95/SciTsr-Logical (HF). License: MIT.
  - TableBank — doc-analysis, *TableBank: A Benchmark Dataset for Table Detection and Recognition*
    (arXiv:1903.01949). Tabellen in gescannten Dokumenten. Bezug: doc-analysis/TableBank (GitHub),
    liminghao1630/TableBank (HF). License: Apache-2.0.
  - DocBank — doc-analysis, *DocBank: A Benchmark Dataset for Document Analysis and Understanding*.
    Dokumente mit 10 Klassen incl. Tables. Bezug: doc-analysis/DocBank (GitHub), maveriq/DocBank
    (HF; size 100K<n<1M). License: Apache-2.0.
  - TableVerse — ByteDance, *TableVerse: A Large-scale Tabletop Dataset with Real-world Grounded
    Layouts* (TableVerse-100K, ~100k reales Tischlayout). Bezug: bytedance.github.io/TableVerse.
    Focus: Manipulation, kein OCR-Struktur-Recognition.
  - SciTables — Rio Kong, *SciTables: A Dataset and Evaluation Framework for Complex Table-to...*
    (VLDB 2026). github.com/NLP-Research-Insights/SciTables.
  - SciTableQA — Rio Kong, *SciTableQA: A Question-Answering Benchmark for Complex Scientific
    Tables*. HF Kehindeajayi01/SciTableQA.
  - Bezug: awesome-table-structure-recognition (Tan-Junwen). Rule 1 erlaubt (reale Mengen für
    Training/Validation); data/dev bleibt Yardstick. Beleg: gescorte Läufe mit Zahl in
    MEASUREMENTS.md.
- 2026-11-21 — Makefile für Windows-User (kein existierendes) — keine; Windows abgedeckt per README (README.md:55,263: Arial-Aktivierung, `.venv\Scripts\activate`, PowerShell-Beispiele), ein Makefile wäre nur Komfort: FINAL läuft über `score_all.py --gt data/dev --pred out` (Stand dev 0.9862 / val96 0.9808, QA 0.960), baut nichts bewiesenes auf ein neues Lineal.
