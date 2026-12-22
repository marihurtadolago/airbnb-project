# Verification · 22 December 2026

## Live checks

All times below use Madrid local time (UTC+1). The evidence files use UTC.

| Time | Observation | Interpretation |
|---|---|---|
| 07:04 | Scheduled check succeeded without a backup task | This run predates cloud activation. |
| 10:27 | Initial backup finished in 13.7 seconds | Azure creation timestamps fall within this interval. |
| 10:29 | Daily command verified existing raw blobs in 2.0 seconds | No duplicate warehouse load. |
| 10:37 | Manual launchd trigger 20261222T093735-9095a8 completed in 3.1 seconds | The corrected agent authenticated, validated all four files and checked the backup in 2.6 seconds. |
| 10:45 | Verified remote metadata and JSON against local records | All four files and the run summary matched. |

| 10:58 | [Slack test](../evidence/slack-verification-2026-12-22.json) | Slack returned HTTP 200 and ok. The message in #pipeline-alerts matched the sender and timestamp. |

The [Azure evidence](../evidence/azure-verification-2026-12-22.json) compares file sizes and SHA-256 values across originals, restored copies and private Blob metadata. All four matched. The remote run summary also matched the local ledger. The 10:37 trigger checked an existing release. Verify the next scheduled start separately.

## Local checks

- **ETL.** A [replay](../evidence/local-replay.json) used cached originals and a fresh warehouse. All 12 checks passed in a run lasting 10 seconds, excluding downloads.
- **Dashboard.** Chrome showed 23,109 listings, a median price of 151.00, 52.1% availability and 1,524,765 reviews. Centro had 9,545 listings. The filters, charts and comparison table rendered.
- **Tests.** Run `python -m unittest discover -s tests -v`. The [ten checks](../evidence/tests-2026-12-22.txt) cover filtering, invalid rows, reloads, rollback, retries, alerts, retention and backup. Dashboard interaction requires the reference database. Blob recovery requires [Azurite](cloud.md). Slack responses in the suite are simulated.
- **Log interpretation.** Some errors around 19:56 UTC on 21 December came from synthetic failures in a temporary database. Match operational runs by ID in logs/runs.jsonl.
