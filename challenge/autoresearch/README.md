# autoresearch – technischer Aufbau

Nur Infrastruktur. Versuchsdesign (program.md, Suchachsen, Keep/Discard-Regeln) ist bewusst nicht hier.

## Start
```bash
cd challenge/autoresearch
docker compose up -d          # baut tablesalt-variant:dev, startet variant-a/b/c
docker exec -it ts-variant-a bash
docker compose down
```

## Layout
| Pfad im Container | Quelle | Zugriff |
|---|---|---|
| `/repo` | tablesalt-Repo | read-only (Scorer, `data/dev`) |
| `/work` | `workspaces/<a|b|c>` | read-write, nur diese Variante |
| `/shared/baseline` | `shared/baseline` | nur Richter schreibt |
| `/shared/proposals` | `shared/proposals` | Varianten legen Vorschläge ab |
| `/shared/adr` | `shared/adr` | akzeptierte ADRs (Richter) |
| `~/.local/share/opencode/auth.json` | Host-Datei | read-only, nicht im Image |

Die Rechte `baseline/` und `adr/` nur für den Richter sind noch Konvention, nicht technisch erzwungen.

## Im Container nutzbar
`tesseract` 5.5.0 (eng, deu), `pytesseract`, Scorer-Deps (`apted`, `lxml`, `pillow`, `numpy`), `opencode` 1.19.3, `OMP_THREAD_LIMIT=1`, je 1 CPU / 1 GiB.

```bash
# OpenCode headless
opencode run --pure -m minimax-coding-plan/MiniMax-M3.1-Flash "..."
# Floor messen (Predictions nach /work, da /repo read-only)
PYTHONDONTWRITEBYTECODE=1 python /repo/baselines/baseline_tesseract.py --gt /repo/data/dev --out /work/pred
python /repo/score_all.py --gt /repo/data/dev --pred /work/pred
```

## Gemessen (siehe `runs/`)
- OpenCode antwortet headless im Container (`runs/c2_opencode_headless.txt`).
- Floor im Container: FINAL 0,341 (Host mit Tesseract 5.5.3: 0,348). Baseline-Lauf 4,8 s für 24 Tabellen; drei parallele Container liefern identische Scores (`runs/c3_floor_in_container.txt`).
- Skalierung: Idle je ~4–8 MiB RAM; 10 Container passen in die Docker-Limits (16 CPUs, 7,7 GiB).

## Offen / bekannt
- Image-Tesseract (5.5.0) ≠ Host (5.5.3): Scores nur innerhalb der Container vergleichen.
- Ziel-Plattform der Challenge ist linux/amd64, Image hier arm64.
- `data/val` (`data/val96` liegt lokal) ist noch nicht in die Prüfung eingebunden.
- CORAL ist noch nicht installiert (braucht eigene Ankündigung/Freigabe).
- Alle Container teilen dieselben OpenCode-Zugangsdaten (Host-`auth.json`).
