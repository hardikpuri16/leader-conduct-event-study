"""BigQuery helper with cost controls (route D2, GDELT).

Every query is dry-run first. It runs only if the dry-run size is under the per-query cap
AND the running total for D2 (logged in logs/bigquery_costs.jsonl) stays under the budget.
Every real run also sets maximum_bytes_billed, so BigQuery itself refuses anything larger."""
import datetime as dt, json, os
from google.cloud import bigquery
from common import LOGS

PROJECT = os.environ["GCP_PROJECT_ID"]
PRICE_PER_TIB = 6.25          # USD, on-demand, US multi-region (third-party sources; check Billing page)
BUDGET_USD = 30.0             # approved total for D2 (raised from $25 to $30 on 2026-11-12)
COST_LOG = LOGS/"bigquery_costs.jsonl"
GIB, TIB = 2**30, 2**40

client = bigquery.Client(project=PROJECT)


def spent_usd():
    if not COST_LOG.exists():
        return 0.0
    return sum(json.loads(l)["billed_usd"] for l in COST_LOG.read_text().splitlines() if l.strip())


def run(sql, label, cap_gib, destination=None, dry_only=False):
    """Dry-run, check caps, then run. Returns a DataFrame (or None if writing to `destination`)."""
    dry = client.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
    est = dry.total_bytes_processed
    est_usd = est / TIB * PRICE_PER_TIB
    print(f"[{label}] dry run: {est/GIB:,.1f} GiB, ~${est_usd:.2f}; spent so far ${spent_usd():.2f} of ${BUDGET_USD:.0f}")
    if dry_only:
        return None
    if est > cap_gib * GIB:
        raise RuntimeError(f"[{label}] {est/GIB:,.1f} GiB is over the {cap_gib} GiB cap; not run.")
    if spent_usd() + est_usd > BUDGET_USD:
        raise RuntimeError(f"[{label}] would push D2 spend over ${BUDGET_USD:.0f}; not run.")
    cfg = bigquery.QueryJobConfig(maximum_bytes_billed=int(cap_gib * GIB))
    if destination:
        cfg.destination = destination
        cfg.write_disposition = "WRITE_TRUNCATE"
    job = client.query(sql, job_config=cfg)
    res = job.result()
    billed = job.total_bytes_billed or 0
    rec = {"utc": dt.datetime.utcnow().isoformat(timespec="seconds"), "label": label, "job_id": job.job_id,
           "bytes_billed": billed, "billed_usd": round(billed / TIB * PRICE_PER_TIB, 4), "destination": destination}
    with open(COST_LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"[{label}] billed {billed/GIB:,.2f} GiB, ~${rec['billed_usd']:.2f}; total now ${spent_usd():.2f}")
    return None if destination else res.to_dataframe()
