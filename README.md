# Zippto Night Owl — Data Analyst Project

This repository analyzes Zippto's midnight-to-4 AM delivery experiment using the supplied v1.1 dataset.

## Deliverables
- `notebooks/zippto_night_owl_analysis.ipynb` — walkthrough notebook.
- `src_analysis.py` — reproducible cleaning and analysis pipeline.
- `sql/business_questions.sql` — DuckDB SQL for the 12 business questions.
- `results/12_answers.md` — answers and methodology.
- `results/metrics.json`, `results/city_summary.csv`, `results/experiment_summary.csv` — result artifacts.
- `report/cfo_memo.md` — one-page CFO decision memo source.
- `report/ai_judgement.md` — AI use, verification and corrected error.
- `project_description.txt` — three-line submission description.
- `dashboard/app.py` — Streamlit dashboard source.

## Dataset setup
Create `data/raw/` and place all supplied source files there:
`orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv`, `cost_sheet.json`, `README.md`, and `questions.md`.

Do not alter the original source files. The pipeline expects the exact source filenames.

## Run
```bash
pip install -r requirements.txt
python src_analysis.py
```

Run SQL using DuckDB:
```bash
duckdb
.read sql/business_questions.sql
```

Run dashboard:
```bash
streamlit run dashboard/app.py
```

## Core definitions
- Night = order timestamp 00:00–03:59 IST.
- Since launch = 28 Sep 2026 00:00 IST onward.
- Cleaned order population = deduplicated, non-test, delivered orders.
- UTC strings ending in `Z` are converted to IST; naive timestamps are treated as IST.
- Refund rows ending `-R` are linked to their original order ID.
- Night fixed costs include every night-enabled store-night, including zero-order nights.

## Main finding
The free-delivery group generated 14.85% more night orders per assigned user than control, but average night contribution margin was -₹24.36/order after allocating ₹20.61 lakh in night store costs. The recommended decision is to keep the offer targeted while improving night unit economics before scaling.

## Reproducibility and integrity
All figures in the answer sheet are calculated from the provided dataset. The results folder contains summary outputs; the raw dataset is not committed in this starter pack. Add the dataset locally under `data/raw/` before rerunning the pipeline.
