"""Shared helpers: paths, download logging, SEC-compliant HTTP session."""
import hashlib, json, os, time, datetime as dt
from pathlib import Path
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
RAW, INTERIM, DATA, LOGS = ROOT/"data/raw", ROOT/"data/interim", ROOT/"data", ROOT/"logs"
for p in (RAW, INTERIM, LOGS):
    p.mkdir(parents=True, exist_ok=True)
load_dotenv(ROOT/".env")
EDGAR_UA = os.getenv("EDGAR_USER_AGENT")  # "name email", set in .env (never committed); SEC requires one


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def log_download(path, url, note=""):
    """Append one line per downloaded file to logs/downloads.jsonl."""
    rec = {"file": str(Path(path).relative_to(ROOT)), "url": url,
           "downloaded_utc": dt.datetime.utcnow().isoformat(timespec="seconds"),
           "bytes": Path(path).stat().st_size, "sha256": sha256(path), "note": note}
    with open(LOGS/"downloads.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


def download(url, dest, headers=None, note=""):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = requests.get(url, headers=headers or {"User-Agent": "leader-event-study (research)"}, timeout=120)
    r.raise_for_status()
    dest.write_bytes(r.content)
    return log_download(dest, url, note)


class SecSession:
    """requests session for sec.gov: required User-Agent, max ~8 requests/second, retries."""
    def __init__(self, rate=8):
        if not EDGAR_UA:
            raise RuntimeError("Set EDGAR_USER_AGENT in .env (see .env.example): sec.gov requires a name and email")
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": EDGAR_UA, "Accept-Encoding": "gzip, deflate"})
        self.min_gap, self.last = 1.0 / rate, 0.0

    def get(self, url, tries=5):
        for i in range(tries):
            wait = self.min_gap - (time.time() - self.last)
            if wait > 0:
                time.sleep(wait)
            self.last = time.time()
            r = self.s.get(url, timeout=60)
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                return None
            time.sleep(2 ** i)  # 429/5xx: back off
        r.raise_for_status()
