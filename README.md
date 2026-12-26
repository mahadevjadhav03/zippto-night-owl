# Zippto Night Owl: are late-night orders making or losing money?

India AI Open, Round 2 (Data Analyst, Gen AI). Analysis of 340k raw order rows, 16 weeks, 4 cities.

## Files
| File | What it does |
|---|---|
| `01_clean.sql` | DuckDB cleaning: IST time fix, city spellings, duplicates, test orders, refunds, delivered only |
| `02_questions.sql` | Queries for the 12 business questions |
| `03_experiment.py` | Free-delivery experiment: randomisation check, effects, CIs, novelty |
| `04_build_data.py` | Data-quality counts, hour-band economics, builds `data/orders_clean.parquet` |
| `05_bonus.py` | Bonus: night users vs day orders, 4-week night demand forecast |
| `app.py` | Streamlit dashboard (reads `data/orders_clean.parquet`) |
| `REPORT.md` | Full report: answers, data quality, unit economics, experiment, CFO memo, AI judgment |

## Reproduce
1. Download the dataset zip from the problem statement and unzip it into the repo root (raw CSVs are not committed because of size).
2. `pip install duckdb pandas scipy numpy pyarrow streamlit`
3. `python 04_build_data.py` then `python 03_experiment.py` (they load `01_clean.sql`), or run the `.sql` files in DuckDB.
4. `streamlit run app.py`

## Key definitions
- Night = placed 00:00 to 04:00 IST. Since launch = on or after 2026-09-28 00:00 IST.
- Margin per order = 22% x (GMV - discount) + delivery fee - rider cost by hour - Rs 7 packaging - night store cost (Rs 2,300 x night-enabled stores x 56 nights, including nights with no orders).
- Refunds are not deducted in the margin (the cost sheet's formula excludes them); a sensitivity with refunds deducted is in the report.
