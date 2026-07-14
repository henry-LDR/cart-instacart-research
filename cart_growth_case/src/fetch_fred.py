"""
FRED macro fetcher — keyless via the public fredgraph.csv endpoint (no API key
needed). Every series ID is logged; invalid IDs are flagged {unavailable} rather
than silently dropped. Raw CSVs cached to data/raw/fred/.
"""
from __future__ import annotations
import io
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "fred"
RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 research (your.email@example.com)"}

# name -> FRED series id (validated on fetch; logged). {benchmark/gov-disclosed}
SERIES = {
    "consumer_sentiment": "UMCSENT",
    "unemployment": "UNRATE",
    "cpi_all": "CPIAUCSL",
    "cpi_food_at_home": "CUSR0000SAF11",
    "real_pce": "PCEC96",
    "real_disp_income": "DSPIC96",
    "retail_food_services_sales": "RSAFS",
    "cocoa_price": "PCOCOUSDM",
    "coffee_price": "PCOFFOTMUSDM",
    "sugar_price": "PSUGAISAUSDM",
}


def fetch_series(series_id: str) -> pd.Series | None:
    cache = RAW / f"{series_id}.csv"
    try:
        if cache.exists():
            txt = cache.read_text(encoding="utf-8")
        else:
            r = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}",
                             headers=UA, timeout=60)
            r.raise_for_status()
            txt = r.text
            cache.write_text(txt, encoding="utf-8")
        df = pd.read_csv(io.StringIO(txt))
        # fredgraph columns: observation_date, <SERIES_ID>  (or DATE, id in older)
        datecol = df.columns[0]; valcol = df.columns[1]
        df[datecol] = pd.to_datetime(df[datecol])
        s = pd.to_numeric(df[valcol], errors="coerce")
        s.index = df[datecol]
        s.name = series_id
        return s.dropna()
    except Exception as e:  # noqa: BLE001
        print(f"  FRED {series_id} FAILED: {type(e).__name__}")
        return None


def fetch_all(log: dict | None = None) -> pd.DataFrame:
    cols, status = {}, {}
    for name, sid in SERIES.items():
        s = fetch_series(sid)
        status[name] = {"series_id": sid, "ok": s is not None,
                        "n": (0 if s is None else len(s)),
                        "last": (None if s is None else str(s.index[-1].date())),
                        "tier": "benchmark"}
        if s is not None:
            cols[name] = s
    if log is not None:
        log.update(status)
    df = pd.DataFrame(cols).sort_index()
    return df


if __name__ == "__main__":
    log = {}
    df = fetch_all(log)
    import json
    print(json.dumps(log, indent=2))
    print("macro monthly frame shape:", df.shape, "range", str(df.index.min().date()), "->", str(df.index.max().date()))
