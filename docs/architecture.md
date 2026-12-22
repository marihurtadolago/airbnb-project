# Architecture

The project compares short-term rentals across Madrid. Inside Airbnb publishes complete sets of files, so we process each release as a **batch**. The Mac checks for updates every morning. A new release triggers the full ETL.

```mermaid
flowchart LR
    A["Inside Airbnb"] --> B["Python download and checks"]
    S["launchd at 07:00"] --> B
    B --> C["Original files"]
    C --> D["DuckDB SQL"]
    D --> E["Clean Parquet"]
    D --> F["Rejected rows and reasons"]
    E --> G["DuckDB warehouse"]
    G --> H["Streamlit and CSV"]
    C --> I["Private Azure Blob storage"]
    J["Run logs"] -->|Summary| I
    J -->|Alerts| K["Slack"]
    B --> J
    D --> J
    G --> J
```

## Why this design?

| Decision | Reason |
|---|---|
| Python coordinates the steps | One script handles downloads, validation, retries and the Azure SDK. |
| DuckDB runs SQL locally | It reads compressed CSV and Parquet directly. The same engine loads the warehouse. |
| One computer | A [local replay](../evidence/local-replay.json) processed nearly ten million rows in 10 seconds with files already downloaded. A cluster would add setup and maintenance. |
| Private cloud storage | The team can recover originals and check run summaries. The warehouse and detailed logs stay on the Mac. |
| Streamlit | Users can compare areas and download grouped results without writing SQL. |

The Mac must be available for the daily check. A local lock prevents overlapping runs. A failed database transaction leaves the last successful release available.

See [daily operation](orchestration_plan.md), [cloud recovery](cloud.md) and [growth scenarios](scalability.md).
