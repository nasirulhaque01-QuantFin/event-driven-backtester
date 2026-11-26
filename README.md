# FOMC Event-Driven Backtester

This event study aligns FOMC policy decisions with trading sessions and measures SPY returns over the next one, two, and five trading days. It uses bootstrap intervals, placebo dates, and a Holm adjustment across horizons.

## Results

Across 65 decisions in 2018–2025, the average five-day return was −0.22%, with a 95% bootstrap interval of −0.87% to +0.40%. The Holm-adjusted placebo p-value was 1.00 at five days. The daily close-to-close design estimates post-decision returns and does not isolate the intraday announcement response.

## Run

Use Python 3.10 or newer in a virtual environment. Supply a CSV with `date` and `SPY` columns and daily adjusted closes spanning 2017–2025.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python run_project.py --prices prices.csv
```

For an exact snapshot rerun, pass `--snapshot-root PATH` instead, where `PATH/data/raw/` contains the original Yahoo chart JSON files. Exact snapshot names and hashes are listed in the metrics.

## Evidence

- [FOMC decision dates](04_event_driven_backtester/data/raw/fomc_dates.csv)
- [Return estimates and inference](04_event_driven_backtester/output/results/metrics.json)
- [Research paper](04_event_driven_backtester/output/pdf/fomc_event_study_paper.pdf)
