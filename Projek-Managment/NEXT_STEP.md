# NEXT_STEP — TableSalt, 2026-11-21

**Eine Aufgabe. Nicht zwei.**

## Jetzt: QA-Anteil heben — Fehlerklasse `collapsed-header-row`

Ziel: QA von 0.960 auf >= 0.975 auf val96, FINAL >= 0.9808 halten.
Hebel laut `challenge/ERRORS.md`: 5/5 dev-QA-Fehler und 15/19 val96-QA-Fehler kommen aus
verschmolzenen Header-Zeilen (nrows um 1 zu klein).

### Nachweis, den diese Aufgabe liefern muss
1. Eine Zeile in `challenge/MEASUREMENTS.md`: val96 QA vorher/nachher, FINAL vorher/nachher.
2. dev bleibt neutral oder besser (24 Tabellen = Rauschen, aber nicht schlechter).
3. Kein GT in der Pipeline, keine neuen Abhaengigkeiten, kein neuer Scorer.

### Regel fuer parallele Agenten
Drei Leases sind erlaubt (max_parallel_sessions = 3), aber **nur eine Aufgabe**:
- `builder`  — schreibt. Nur eine Session gleichzeitig.
- `verifier` — liest, laesst Tests/Scorer laufen, schreibt nichts. Widerspricht mit Zahl.
- `researcher` — liest Fehlerbilder und Beispiele, liefert dem Builder konkrete Tabellen-ids.

Alle drei arbeiten an DIESER Aufgabe. Wer eine andere Aufgabe anfaengt, ist ausserhalb des Contracts.

## Danach (erst wenn oben belegt ist)
D3 Board-Wahrheit: jede Zeile in `metrics/LEADERBOARD.md` mit Messstatus `gemessen`/`berichtet`.
D4 Abgabepfad einmal end-to-end. D1 Arbeitsbaum committet und gepusht. D5 Tagesbericht.

---
_Accepted via hai-mcp_
- at: 2026-11-21T11:47:29+0100
- reason: Eine Aufgabe fuer den Hackathon-Tag: collapsed-header-row / QA. Parallele Agenten, eine Aufgabe.
- gate: nonce
