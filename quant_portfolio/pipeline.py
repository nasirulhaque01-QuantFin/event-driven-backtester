from __future__ import annotations

import hashlib
import json
import math

from datetime import datetime, timezone
from pathlib import Path

from typing import Iterable

import numpy as np
import pandas as pd


SEED = 20260929
TICKERS = ["SPY", "QQQ", "IWM", "TLT", "GLD", "EFA", "EEM", "VNQ"]


def _json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=float), encoding="utf-8")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _project_dirs(root: Path, name: str) -> dict[str, Path]:
    base = root / name
    out = base / "output"
    paths = {
        "base": base,
        "raw": base / "data" / "raw",
        "processed": base / "data" / "processed",
        "results": out / "results",
        "figures": out / "figures",
        "pdf": out / "pdf",
    }
    for p in paths.values():
        p.mkdir(parents=True, exist_ok=True)
    return paths


def load_yahoo(path: Path, ticker: str) -> pd.Series:
    obj = json.loads(path.read_text(encoding="utf-8"))
    result = obj["chart"]["result"][0]
    ts = pd.to_datetime(result["timestamp"], unit="s", utc=True).tz_convert(None).normalize()
    quote = result["indicators"]["quote"][0]
    adj = result["indicators"].get("adjclose", [{}])[0].get("adjclose")
    vals = adj if adj else quote["close"]
    s = pd.Series(vals, index=ts, name=ticker, dtype=float).dropna()
    return s[~s.index.duplicated(keep="last")].sort_index()


def load_prices(root: Path) -> tuple[pd.DataFrame, dict]:
    raw = root / "data" / "raw"
    series = []
    hashes = {}
    for ticker in TICKERS:
        path = raw / f"{ticker}.yahoo.json"
        if not path.exists() or path.stat().st_size < 1000:
            raise FileNotFoundError(f"Missing valid retained snapshot: {path}")
        series.append(load_yahoo(path, ticker))
        hashes[path.name] = _sha256(path)
    prices = pd.concat(series, axis=1).sort_index()
    prices = prices.loc["2006-01-01":].ffill(limit=3).dropna()
    meta = {
        "source": "Yahoo Finance public chart endpoint",
        "downloaded_utc": datetime.now(timezone.utc).isoformat(),
        "start": str(prices.index.min().date()),
        "end": str(prices.index.max().date()),
        "observations": int(len(prices)),
        "tickers": TICKERS,
        "sha256": hashes,
    }
    return prices, meta


def _save_svg_line(path: Path, x: Iterable, ys: list[tuple[str, Iterable, str]], title: str, y_label: str = ""):
    x = np.asarray(list(x))
    values = np.concatenate([np.asarray(list(y), dtype=float) for _, y, _ in ys])
    lo, hi = np.nanmin(values), np.nanmax(values)
    if hi <= lo:
        hi = lo + 1
    w, h, ml, mt, mr, mb = 1200, 520, 80, 60, 30, 70
    px = lambda i: ml + i * (w - ml - mr) / max(1, len(x) - 1)
    py = lambda v: mt + (hi - v) * (h - mt - mb) / (hi - lo)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             '<rect width="100%" height="100%" fill="#fbfcfe"/>',
             f'<text x="{ml}" y="32" font-family="Arial" font-size="24" font-weight="700" fill="#12233f">{title}</text>',
             f'<line x1="{ml}" y1="{h-mb}" x2="{w-mr}" y2="{h-mb}" stroke="#7b8794"/>',
             f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{h-mb}" stroke="#7b8794"/>']
    for q in range(5):
        v = lo + q * (hi - lo) / 4
        yy = py(v)
        parts += [f'<line x1="{ml}" y1="{yy:.1f}" x2="{w-mr}" y2="{yy:.1f}" stroke="#e3e8ef"/>',
                  f'<text x="{ml-8}" y="{yy+4:.1f}" text-anchor="end" font-family="Arial" font-size="14" fill="#52606d">{v:.2f}</text>']
    for j, (name, y, color) in enumerate(ys):
        y = np.asarray(list(y), dtype=float)
        pts = " ".join(f"{px(i):.1f},{py(v):.1f}" for i, v in enumerate(y) if np.isfinite(v))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        parts.append(f'<rect x="{w-260}" y="{25+j*24}" width="18" height="4" fill="{color}"/><text x="{w-234}" y="{31+j*24}" font-family="Arial" font-size="14" fill="#253858">{name}</text>')
    if y_label:
        parts.append(f'<text x="18" y="{h/2}" transform="rotate(-90 18 {h/2})" text-anchor="middle" font-family="Arial" font-size="14" fill="#52606d">{y_label}</text>')
    parts.append('</svg>')
    path.write_text("\n".join(parts), encoding="utf-8")


FOMC_DATES = {
    2018: ["01-31","03-21","05-02","06-13","08-01","09-26","11-08","12-19"],
    2019: ["01-30","03-20","05-01","06-19","07-31","09-18","10-30","12-11"],
    2020: ["01-29","03-03","03-15","04-29","06-10","07-29","09-16","11-05","12-16"],
    2021: ["01-27","03-17","04-28","06-16","07-28","09-22","11-03","12-15"],
    2022: ["01-26","03-16","05-04","06-15","07-27","09-21","11-02","12-14"],
    2023: ["02-01","03-22","05-03","06-14","07-26","09-20","11-01","12-13"],
    2024: ["01-31","03-20","05-01","06-12","07-31","09-18","11-07","12-18"],
    2025: ["01-29","03-19","05-07","06-18","07-30","09-17","10-29","12-10"],
}


def _holm(pvals: dict[int,float]) -> dict[int,float]:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    out, prev = {}, 0.0
    for rank,(h,p) in enumerate(items):
        adj = min(1.0, max(prev, (m-rank)*p))
        out[h], prev = adj, adj
    return out


def _two_sided_sign_p(wins: int, n: int) -> float:
    probs = np.array([math.comb(n, k) for k in range(n + 1)], dtype=float) / (2.0 ** n)
    lower = probs[:wins + 1].sum()
    upper = probs[wins:].sum()
    return float(min(1.0, 2 * min(lower, upper)))


def run_event(root: Path, prices: pd.DataFrame, source_meta: dict) -> dict:
    p = _project_dirs(root, "04_event_driven_backtester")
    spy = prices["SPY"].loc["2017-01-01":"2025-12-31"]
    events = pd.DataFrame([{"calendar_date": f"{year}-{md}", "event": "FOMC policy decision"} for year, mds in FOMC_DATES.items() for md in mds])
    events["calendar_date"] = pd.to_datetime(events.calendar_date)
    events.to_csv(p["raw"] / "fomc_dates.csv", index=False)
    horizons = [1,2,5]
    rows = []
    dates = spy.index
    for e in events.calendar_date:
        i = dates.searchsorted(e)
        if i >= len(dates)-max(horizons):
            continue
        event_date = dates[i]
        row = {"calendar_date": e, "market_date": event_date}
        for h in horizons:
            path = spy.iloc[i:i+h+1]
            row[f"return_{h}d"] = float(path.iloc[-1]/path.iloc[0]-1)
            row[f"mae_{h}d"] = float((path/path.iloc[0]-1).min())
        rows.append(row)
    study = pd.DataFrame(rows)
    study.to_csv(p["processed"] / "event_returns.csv", index=False)
    rng = np.random.default_rng(SEED)
    event_market_dates = set(pd.to_datetime(study.market_date))
    candidates = [d for d in dates[252:-6] if d not in event_market_dates]
    result = {}
    raw_p = {}
    for h in horizons:
        vals = study[f"return_{h}d"].to_numpy()
        boots = [rng.choice(vals, len(vals), replace=True).mean() for _ in range(5000)]
        placebo_means = []
        for _ in range(3000):
            chosen = rng.choice(candidates, len(vals), replace=False)
            pr = [float(spy.loc[d:].iloc[h]/spy.loc[d:].iloc[0]-1) for d in chosen]
            placebo_means.append(np.mean(pr))
        pval = float((1+np.sum(np.abs(placebo_means)>=abs(vals.mean())))/(len(placebo_means)+1))
        raw_p[h] = pval
        result[str(h)] = {"n": len(vals), "mean": float(vals.mean()), "median": float(np.median(vals)), "hit_rate": float(np.mean(vals>0)), "mean_max_adverse_excursion": float(study[f"mae_{h}d"].mean()), "bootstrap_ci95": [float(np.quantile(boots,.025)),float(np.quantile(boots,.975))], "matched_day_randomization_p": pval, "placebo_mean": float(np.mean(placebo_means))}
    adjusted = _holm(raw_p)
    robustness_rows = []
    for h in horizons:
        result[str(h)]["holm_adjusted_p"] = adjusted[h]
        vals = study[f"return_{h}d"].to_numpy()
        qlo, qhi = np.quantile(vals, [0.05, 0.95])
        non_emergency = ~study["calendar_date"].isin(pd.to_datetime(["2020-03-03", "2020-03-15"]))
        pre2022 = study["calendar_date"] < pd.Timestamp("2022-01-01")
        post2022 = ~pre2022
        wins = int(np.sum(vals > 0))
        robust = {
            "horizon": h,
            "winsorized_mean": float(np.clip(vals, qlo, qhi).mean()),
            "mean_excluding_emergency_2020": float(study.loc[non_emergency, f"return_{h}d"].mean()),
            "mean_2018_2021": float(study.loc[pre2022, f"return_{h}d"].mean()),
            "mean_2022_2025": float(study.loc[post2022, f"return_{h}d"].mean()),
            "sign_test_p": _two_sided_sign_p(wins, len(vals)),
        }
        result[str(h)]["robustness"] = robust
        robustness_rows.append(robust)
    metrics = {"sample": {"event_count": len(study), "start": str(study.market_date.min().date()), "end": str(study.market_date.max().date()), "horizons": horizons}, "horizons": result, "robustness": robustness_rows, "source": source_meta, "identification": "Conditional association using daily closes; not a causal or intraday announcement estimate."}
    _json(p["results"] / "metrics.json", metrics)
    pd.DataFrame(robustness_rows).to_csv(p["results"] / "robustness.csv", index=False)
    means = [result[str(h)]["mean"]*100 for h in horizons]
    lo = [result[str(h)]["bootstrap_ci95"][0]*100 for h in horizons]
    hi = [result[str(h)]["bootstrap_ci95"][1]*100 for h in horizons]
    _save_svg_line(p["figures"] / "event_horizon_means.svg", horizons, [("Mean event return (%)",means,"#7c3aed"),("95% CI lower",lo,"#94a3b8"),("95% CI upper",hi,"#94a3b8")], "FOMC event returns with bootstrap bounds", "Percent")
    return metrics
