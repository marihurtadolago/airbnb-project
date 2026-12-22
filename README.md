# Madrid Short-Term Rental Observatory

Data engineering semester project (Universidad San Jorge, 2026-27).

The project studies where Airbnb accommodation is concentrated in Madrid and how its advertised availability and review activity vary across neighbourhoods and over time. It combines four related Inside Airbnb datasets for Madrid (snapshot 2026-09-17): listings, calendar, reviews and neighbourhoods.

## Technology

| Area | Choice |
|---|---|
| Main language | Python |
| Validation and transformation | DuckDB SQL, run from Python |
| Data format | Parquet |
| Data warehouse | DuckDB (local) |
| Orchestration | macOS launchd, daily at 07:00 local time (provisional) |
| Cloud storage | Azure Blob Storage, accessed through the Python SDK |
| Dashboard | Streamlit, local read-only analytics |

## Pipeline

```text
Inside Airbnb -> download -> validate raw -> Azure Blob backup when enabled
  -> DuckDB SQL -> curated Parquet (+ rejects) -> local DuckDB -> Streamlit
Run history -> local logs + reduced JSON summaries in private Blob storage
```

The daily run checks the Inside Airbnb index for the latest Madrid snapshot. It validates and loads a new snapshot into DuckDB, then records it in `processed_snapshots` in the same transaction. An already-loaded snapshot ends the run successfully without reprocessing files. Optional Blob backup runs through the Python SDK. An existing snapshot still receives a backup check when configured.

### Results for snapshot 2026-09-17

| Dataset | Rows read | Valid | Rejected |
|---|---:|---:|---:|
| Neighbourhoods | 128 | 128 | 0 |
| Listings | 23,109 | 23,109 | 0 |
| Calendar | 8,438,629 | 8,438,629 | 0 |
| Reviews | 1,524,765 | 1,524,765 | 0 |

The integration produces a listing-level summary of 23,109 rows and passes all 12 quality checks in about 10 seconds. Full details: [evidence/2026-09-17_integration_report.json](evidence/2026-09-17_integration_report.json).

## Explore the results

After [setup](#how-to-run) and the first load, run `python -m streamlit run dashboard/app.py` from the repository root. Open http://127.0.0.1:8501 and choose one publication. The reference release contains 23,109 listings. Centro accounts for 41.3% of them and 56.9% of recorded reviews. A blocked date cannot establish occupancy.

[Results and methods](docs/insights.md) · [Aggregate output](evidence/madrid-2026-09-17.txt) · [Demo guide](docs/demo.md)

## Documentation

| Document | Content |
|---|---|
| [Data lifecycle mapping](docs/lifecycle.md) | How data moves through each lifecycle stage |
| [Architecture and cluster design](docs/architecture.md) | System components, data organisation and cluster decision |
| [Orchestration plan](docs/orchestration_plan.md) | Daily schedule, tasks, idempotency and production setup |
| [Data warehouse model](docs/data_model.md) | Star schema, design decisions and open questions (in progress) |
| [Logging and alerting](docs/logging_alerting.md) | What is logged, where, alert rules and the webhook channel |
| [Checkpoint 2 status](docs/checkpoint2_status.md) | Written status update for Checkpoint 2 |

## Final report index

| Topic | Evidence |
|---|---|
| Four related sources and selection rationale | [Datasets](docs/datasets.md) |
| Results, consumers and export design | [Insights](docs/insights.md) and [delivery](docs/delivery.md) |
| Storage SDK, restore and deployment | [Cloud runbook](docs/cloud.md) |
| Performance and cost at four scales | [Scalability](docs/scalability.md) and [cost model](docs/cloud_costs.md) |
| Data protection | [Privacy](docs/privacy.md) |
| Checks and limitations | [Verification](docs/verification.md) |

## Current status · 22 December 2026

The local ETL, launchd schedule, read-only dashboard, SQL warehouse, alert logic and manual log retention are implemented. The [live Azure check](evidence/azure-verification-2026-12-22.json) verified the private container, the four recovered files (206,361,933 bytes) and the remote summary of a manual launchd trigger. Processing and DuckDB stay on the Mac. The [Slack test](evidence/slack-verification-2026-12-22.json) reached #pipeline-alerts. The next timed start still needs a separate check. See the [submission review](docs/review.md) for evidence and outstanding checks.

Run `python -m unittest discover -s tests -v` for the offline suite and `python -m evidence.insights` for the reference publication. See [verification](docs/verification.md) for conditional checks.

## Repository structure

```text
README.md                 project overview (this file)
requirements.txt          Python dependencies
.env.example              template for local secrets (Azure connection string, alert webhook)
config/sources.json       Inside Airbnb URLs, files and default snapshot
pipeline/
  cloud.py                optional private Blob backup and verified restore
  retention.py            daily log expiry preview and explicit deletion
  utils.py                shared folders, configuration and logger
  monitoring.py           task timings, run history (logs/runs.jsonl) and alert rules
  alerts.py               sends alerts to the team chat through a webhook
  ingestion.py            download and validate the raw files (tasks 2 and 4)
  integration.py          clean, combine and validate the data with DuckDB (tasks 5-7)
  run_daily.py            discover and process the latest snapshot
  warehouse.py            load the warehouse and register the snapshot atomically
dashboard/                Streamlit app and aggregate queries
tests/                    synthetic pipeline and dashboard checks
deploy/install_launch_agent.py  install the provisional macOS schedule
sql/load_snapshot.sql     load dimensions and facts from curated Parquet
sql/create_tables.sql     data warehouse schema (star schema)
docs/                     lifecycle, architecture, orchestration, data model, logging and alerting, Checkpoint 2 status
evidence/
  2026-09-17_integration_report.json        validation and integration results
  benchmark_star_vs_snowflake.py            star vs snowflake measurement (data model decision)
  benchmark_star_vs_snowflake_2026-09-17.json  its results
```

Local folders `data/`, `warehouse/` and `logs/` are created by the pipeline and excluded by `.gitignore`.

## How to run

Use Python 3.12 from the repository root. Leave Azure and webhook settings unset for local-only operation.

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Run discovery, ingestion, quality checks and the warehouse load:

```bash
python -m pipeline.run_daily
python -m pipeline.run_daily --force-snapshot-date 2026-09-17
```

The runner works on Windows, macOS and Linux. Each task is retried and has a
60-minute timeout, as described in the orchestration plan. Only one run at a time
is allowed: a second run exits and sends a warning.

The second command explicitly reloads that snapshot. The database is
`warehouse/airbnb.duckdb`. Query `processed_snapshots` for load history and
`vw_listing_summary` for the latest listing-level results.

To install and test the provisional schedule on macOS:

```bash
python deploy/install_launch_agent.py
launchctl kickstart "gui/$(id -u)/org.madrid-airbnb.daily"
launchctl print "gui/$(id -u)/org.madrid-airbnb.daily"
```

When using Azure CLI, run `az login` and check `command -v az` before installing the agent. The installer adds the detected CLI directory to the agent's PATH. Reinstall after moving the CLI. Configure only one Azure authentication option in the ignored .env file. See [the cloud runbook](docs/cloud.md).

The agent runs at 07:00 in the Mac's local time zone while the user is logged in.
The Mac must be powered on. Check `logs/launchd.log` and `logs/runs.jsonl` for
results.

Optional: send a test alert (needs `ALERT_WEBHOOK_URL` in `.env`) and repeat the star vs snowflake measurement:

```bash
python -m pipeline.alerts --test
python evidence/benchmark_star_vs_snowflake.py
```

Each run writes its log to `logs/pipeline_<date>.log` and one summary line to `logs/runs.jsonl`.

## Data

Source data is not stored in this repository. It is downloaded from [Inside Airbnb](https://insideairbnb.com/get-the-data/). Credentials, such as the Azure connection string, are kept in a local `.env` file and are never committed.
