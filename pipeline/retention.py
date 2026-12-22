"""List expired daily log files. Removal requires an explicit --apply."""

import argparse
from datetime import UTC, date, datetime, timedelta
from pipeline.utils import LOGS_DIR


def expired(root, today):
    for path in sorted(root.glob("pipeline_????-??-??.log")):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            day = date.fromisoformat(path.stem.removeprefix("pipeline_"))
        except ValueError:
            continue
        if day < today - timedelta(days=30):
            yield path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    for path in expired(LOGS_DIR, datetime.now(UTC).date()):
        print(path.name)
        if args.apply:
            path.unlink()
