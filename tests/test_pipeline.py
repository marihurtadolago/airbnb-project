"""Tiny offline fixtures. Real files, SQL and transaction boundaries, isolated secrets."""

import gzip
import logging
import json
import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch, Mock

import duckdb
import requests

from dashboard.queries import read, snapshots

from pipeline import (
    alerts,
    cloud,
    ingestion,
    integration,
    monitoring,
    run_daily,
    utils,
    warehouse,
)
from pipeline.retention import expired

DAY = "2026-09-17"


class Pipeline(unittest.TestCase):
    def setUp(self):
        # Do not record synthetic failures in the operational log.
        self.addCleanup(logging.disable, logging.root.manager.disable)
        logging.disable(logging.CRITICAL)
        self.dir = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(self.dir)
        self.db = self.root / "test.duckdb"
        self.enterContext(
            patch.dict(
                os.environ,
                AZURE_STORAGE_CONNECTION_STRING="",
                AZURE_STORAGE_ACCOUNT="",
                ALERT_WEBHOOK_URL="",
            )
        )
        for mod, key, val in [
            (utils, "DATA_DIR", self.root / "data"),
            (warehouse, "WAREHOUSE_FILE", self.db),
            (monitoring, "RUNS_FILE", self.root / "runs.jsonl"),
            (run_daily, "LOGS_DIR", self.root),
        ]:
            self.enterContext(patch.object(mod, key, val))
        self.raw = utils.snapshot_dirs(DAY)["raw"]
        self.raw.mkdir(parents=True)
        (self.raw / "neighbourhoods.csv").write_text(
            "neighbourhood_group,neighbourhood\nCentro,Sol\n"
        )
        self.write(
            "listings",
            "id,host_id,neighbourhood_cleansed,neighbourhood_group_cleansed,room_type,accommodates,price,last_scraped\n"
            "1,4,Sol,Centro,Private room,2,bad,2026-09-19\n"
            "2,5,Sol,Centro,Private room,-1,90,2026-09-19\n",
        )
        self.write(
            "calendar",
            "listing_id,date,available,minimum_nights,maximum_nights\n"
            "1,2026-09-19,t,1,9\n1,2026-09-20,f,1,9\n2,2026-09-19,t,1,2\n",
        )
        self.write(
            "reviews",
            "listing_id,id,date\n1,5,2026-09-18\n1,6,2026-09-18\n1,7,2030-01-01\n",
        )

    def write(self, name, data):
        with gzip.open(self.raw / (name + ".csv.gz"), "wt") as f:
            f.write(data)

    def test_quality(self):
        ingestion.validate_raw(DAY)
        counts = integration.transform_clean(DAY)
        self.assertEqual(counts["listings"]["price_unparseable"], 1)
        for key in ["calendar", "listings", "reviews"]:
            self.assertEqual(counts[key]["rows_rejected"], 1)
        reject = utils.snapshot_dirs(DAY)["rejected"] / "listings.parquet"
        self.assertEqual(
            duckdb.read_parquet(str(reject)).fetchall()[0][-1], "invalid accommodates"
        )

    def test_missing_columns(self):
        self.write("calendar", "listing_id\n1\n")
        with self.assertRaises((ValueError, RuntimeError)):
            ingestion.validate_raw(DAY)

    def test_daily_reload_new_version_and_rollback(self):
        with patch.object(sys, "argv", ["run", "--force-snapshot-date", DAY]):
            run_daily.main()
            run_daily.main()
        with patch.object(sys, "argv", ["run"]), patch.object(
            run_daily, "discover_snapshot", lambda: DAY
        ), patch.object(run_daily, "download_files", side_effect=AssertionError):
            run_daily.main()
        summary = json.loads(monitoring.RUNS_FILE.read_text().splitlines()[-1])
        self.assertEqual(summary["outcome"], "already_loaded")
        homes, cal, revs = read(DAY, self.db)
        self.assertEqual((len(homes), cal.days.sum(), revs.reviews.sum()), (1, 2, 2))
        self.assertTrue(homes.price.isna().all())
        self.assertEqual(homes.availability.iloc[0], 0.5)
        import shutil

        later = "2026-12-01"
        shutil.copytree(
            utils.snapshot_dirs(DAY)["curated"], utils.snapshot_dirs(later)["curated"]
        )
        warehouse.load_warehouse(later, "later")
        self.assertEqual(snapshots(self.db), [later, DAY])
        self.assertEqual(read(later, self.db)[0].reviews.sum(), 2)
        broken = self.root / "broken.sql"
        broken.write_text("DELETE FROM fact_review; SELECT * FROM absent;")
        with patch.object(warehouse, "LOAD_FILE", broken), self.assertRaises(
            duckdb.Error
        ):
            warehouse.load_warehouse(DAY, "bad")
        self.assertEqual(read(DAY, self.db)[0].reviews.sum(), 2)

    def test_alert_threshold(self):
        with patch.object(monitoring, "send_alert") as notify:
            for n in [1, 2]:
                monitoring.check_rejections(
                    {"reviews": {"rows_read": 100, "rows_rejected": n}}
                )
            notify.assert_called_once()
        with patch.dict(
            os.environ, ALERT_WEBHOOK_URL="https://invalid.example"
        ), patch.object(alerts.requests, "post") as post:
            post.return_value.is_redirect = False
            self.assertTrue(alerts.send_alert("INFO", "test"))
            post.assert_called_once()
            post.side_effect = requests.ConnectionError()
            self.assertFalse(alerts.send_alert("WARNING", "offline"))

    def test_slack_receipt(self):
        # The HTTP client is mocked. No workspace credentials are involved.
        with patch.dict(
            os.environ, ALERT_WEBHOOK_URL="https://hooks.slack.com/example"
        ), patch.object(alerts.requests, "post") as post:
            response = post.return_value
            response.is_redirect = False
            response.status_code = 200
            response.text = "ok"
            self.assertTrue(alerts.send_alert("INFO", "test"))
            self.assertEqual(
                post.call_args.kwargs["json"],
                {"text": "[INFO] Madrid Airbnb pipeline: test"},
            )
            self.assertFalse(post.call_args.kwargs["allow_redirects"])
            response.text = "invalid_payload"
            self.assertFalse(alerts.send_alert("INFO", "test"))
            response.is_redirect = True
            response.text = "ok"
            self.assertFalse(alerts.send_alert("INFO", "test"))

    def test_transient_retry(self):
        attempt = Mock(side_effect=[requests.ConnectionError(), 42])
        attempt.__name__ = "download_files"
        self.assertEqual(run_daily.run_task({}, attempt, retry_delay=0), 42)
        self.assertEqual(attempt.call_count, 2)

    def test_retention(self):
        for name in [
            "pipeline_2026-11-20.log",
            "pipeline_2026-11-21.log",
            "launchd.log",
            "runs.jsonl",
        ]:
            (self.root / name).touch()
        self.assertEqual(
            list(expired(self.root, date(2026, 12, 21))),
            [self.root / "pipeline_2026-11-20.log"],
        )

    def test_write_once(self):
        client = Mock()
        props = client.get_blob_client.return_value.get_blob_properties.return_value
        file = self.raw / "reviews.csv.gz"
        props.size = file.stat().st_size
        props.metadata = {"sha256": "different"}
        with self.assertRaises(ValueError):
            cloud.store(client, "raw/test", file)
        client.get_blob_client.return_value.upload_blob.assert_not_called()

    @unittest.skipUnless(
        os.getenv("TEST_AZURITE") == "1", "Enable a local Azurite instance first"
    )
    def test_blob_roundtrip(self):
        import uuid

        name = "test-" + uuid.uuid4().hex
        with patch.dict(
            os.environ, AZURE_STORAGE_CONNECTION_STRING="UseDevelopmentStorage=true"
        ), patch.object(
            cloud,
            "load_config",
            return_value=dict(utils.load_config(), azure_container=name),
        ):
            client = cloud.container(create=True)
            try:
                checksums = cloud.backup_raw(DAY)
                self.assertEqual(checksums, cloud.backup_raw(DAY))
                dest = self.root / "restore"
                cloud.restore(DAY, dest)
                self.assertEqual(
                    checksums, {p.name: cloud.digest(p) for p in dest.iterdir()}
                )
                with self.assertRaises(FileExistsError):
                    cloud.restore(DAY, dest)
                cloud.backup_log(dict(run_id="safe", status="failed", error="private"))
                self.assertNotIn(
                    b"private", client.download_blob("logs/safe.json").readall()
                )
            finally:
                client.delete_container()
