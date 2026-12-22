# Daily pipeline

## 1. Schedule

The Mac runs `python -m pipeline.run_daily` at **07:00 Madrid time** through launchd. Logs use UTC. The Mac must be on and the user logged in. See [installation](../README.md#how-to-run).

## 2. What happens each day?

```mermaid
flowchart TD
    A["launchd at 07:00 local time"] --> B{"Latest publication loaded?"}
    B -- Yes --> C{"Azure enabled?"}
    C -- Yes --> D["Validate local originals and verify Blob backup"]
    C -- No --> E["Already loaded"]
    D --> E
    B -- No --> F["Download missing files and validate"]
    F --> G["Back up originals if enabled"]
    G --> H["Clean, aggregate and validate"]
    H --> I["Commit warehouse and snapshot record together"]
    I --> J["Local run ledger"]
    E --> J
    J --> K["Reduced Azure summary when enabled"]
```

## 3. Preventing duplicate loads

The runner locks `logs/daily.lock` so two writers cannot run together. It checks `processed_snapshots` in DuckDB. An existing date returns `already_loaded` after the configured backup check. A new date returns `loaded` after a successful transaction. A failed load can be retried without losing earlier releases.

## 4. Run and check

- Normal check: `python -m pipeline.run_daily`.
- Reload a known date after a correction: `python -m pipeline.run_daily --force-snapshot-date 2026-09-17`. This reuses local originals and skips discovery and the freshness warning.
- Match the run ID in `logs/launchd.log`, `logs/runs.jsonl` and the [Azure summary](cloud.md). A manual launchd test confirms the agent can run. Check the next timed start separately.

## 5. Tasks and dependencies
The runner uses a one-hour deadline for each task wrapped in run_task. A timeout ends the run. Eligible retries wait 5, 10 and 20 minutes in sequence.

| Function | Scope | Retries |
|---|---|---:|
| discover_snapshot | Find latest complete publication links | 3 |
| snapshot_is_loaded | Read the ledger, skipped on a forced load | 0 |
| download_files | Fetch missing originals | 3 |
| validate_raw | Check columns and rows | 0 |
| backup_raw | Verify or store all four originals when enabled | 2 |
| transform_clean | Split valid and rejected records | 1 |
| aggregate_all | Summarise availability and reviews separately | 1 |
| validate_curated | Enforce the twelve final checks | 0 |
| load_warehouse | Reconcile data and register success atomically | 2 |

A forced load selects the requested date directly. Final summary archival is best effort. Failure raises a warning after local logging.

## 6. Production alternative

An always-on VM can use [the cron example](../deploy/madrid.cron) at 06:00 UTC. That corresponds to 07:00 in winter and 08:00 in summer in Madrid. Keep one scheduler active and use a persistent disk. See [deployment notes](cloud.md).
