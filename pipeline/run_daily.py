"""Discover and load the latest Madrid snapshot, or explicitly reload one date."""

import argparse
import fcntl
import re
from datetime import date

import requests

from pipeline.ingestion import download_files, validate_raw
from pipeline.integration import aggregate_all, transform_clean, validate_curated
from pipeline.monitoring import check_freshness, check_rejections, monitored_run, monitored_task
from pipeline.utils import LOGS_DIR, get_logger, load_config
from pipeline.warehouse import load_warehouse, snapshot_is_loaded

log = get_logger("run_daily")


@monitored_task
def discover_snapshot() -> str:
    config = load_config()
    response = requests.get(config["index_url"], timeout=60)
    response.raise_for_status()
    pattern = rf"""{re.escape(config['base_url'])}/(\d{{4}}-\d{{2}}-\d{{2}})/([^"'<>\s?]+)"""
    published = {}
    for value, path in re.findall(pattern, response.text):
        published.setdefault(date.fromisoformat(value), set()).add(path)

    if not published:
        raise RuntimeError("The Inside Airbnb index lists no Madrid snapshots")
    latest = max(published)
    missing = set(config["files"].values()) - published[latest]
    if missing:
        raise RuntimeError(f"Madrid snapshot {latest} is missing links for {sorted(missing)}")
    return latest.isoformat()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force-snapshot-date", type=date.fromisoformat, metavar="YYYY-MM-DD")
    args = parser.parse_args()
    forced = args.force_snapshot_date.isoformat() if args.force_snapshot_date else None

    with (LOGS_DIR / "daily.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log.info("Another daily pipeline run holds the lock")
            return

        with monitored_run(forced or "latest") as run:
            snapshot = forced or discover_snapshot()
            run["snapshot_date"] = snapshot
            if not forced:
                check_freshness(snapshot)
                if snapshot_is_loaded(snapshot):
                    run["outcome"] = "already_loaded"
                    log.info("Snapshot %s is already loaded", snapshot)
                    return

            download_files(snapshot)
            validate_raw(snapshot)
            counts = transform_clean(snapshot)
            check_rejections(counts)
            aggregate_all(snapshot)
            validate_curated(snapshot)
            run["warehouse_rows"] = load_warehouse(snapshot, run["run_id"])
            run["outcome"] = "loaded"
            log.info("Snapshot %s loaded: %s", snapshot, run["warehouse_rows"])


if __name__ == "__main__":
    main()
