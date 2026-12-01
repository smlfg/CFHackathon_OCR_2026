# TableSalt OCR leaderboard — val96

1 scored models · dataset `val96` · official objective **S = 0.85 · TEDS_w + 0.15 · QA**, TEDS_w = T0 10% · T1 20% · T2 30% · T3 40% (degradation tiers).
Tie-break: CellF1 0.85·TEDS_w + 0.15·QA = S.

| # | Model | Params | Quant | fmt | T0 | T1 | T2 | T3 | QA | CellF1 | FINAL | s/table |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | MinerU2.5 1.2B | 1.20B | bf16 | auto | 0.986 | 0.975 | 0.945 | 0.963 | 0.960 | 0.936 | **0.9621** | 2.3 |

## Objective decomposition (per run)

| Model | T0×0.10 | T1×0.20 | T2×0.30 | T3×0.40 | TEDS_w | 0.85×TEDS_w | QA | 0.15×QA | S |
|---|---|---|---|---|---|---|---|---|---|
| MinerU2.5 1.2B | 0.0986 | 0.1949 | 0.2835 | 0.3853 | 0.9623 | 0.8180 | 0.9604 | 0.1441 | **0.9620** |
