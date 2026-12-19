"""Step 2.2a: download free S&P 500 point-in-time membership sources (fallback until CRSP)."""
from common import RAW, download

SRC = {
    "fja05680/sp500_ticker_start_end.csv": "https://raw.githubusercontent.com/fja05680/sp500/master/sp500_ticker_start_end.csv",
    "fja05680/sp500_historical_components_updated.csv": "https://raw.githubusercontent.com/fja05680/sp500/master/S%26P%20500%20Historical%20Components%20%26%20Changes%20(Updated).csv",
    "pitindex/sp500_changes.csv": "https://raw.githubusercontent.com/arielNacamulli/pitindex/master/pitindex/data/sp500_changes.csv",
    "pitindex/sp500_current.csv": "https://raw.githubusercontent.com/arielNacamulli/pitindex/master/pitindex/data/sp500_current.csv",
    "pitindex/sp500_seed.csv": "https://raw.githubusercontent.com/arielNacamulli/pitindex/master/pitindex/data/sp500_seed.csv",
    "pitindex/ticker_renames.csv": "https://raw.githubusercontent.com/arielNacamulli/pitindex/master/data/ticker_renames.csv",
    "pitindex/LICENSE": "https://raw.githubusercontent.com/arielNacamulli/pitindex/master/LICENSE",
    "fja05680/LICENSE": "https://raw.githubusercontent.com/fja05680/sp500/master/LICENSE",
}
for rel, url in SRC.items():
    rec = download(url, RAW/"sp500"/rel, note="S&P 500 membership fallback")
    print(rel, rec["bytes"])
