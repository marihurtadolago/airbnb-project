# Data lifecycle

A **snapshot** is one publication of the four Madrid files. Its date identifies the version. The 17 September 2026 release was collected on 19–22 September. Calendar days and review dates have their own meaning.

```mermaid
flowchart TD
    A["Inside Airbnb"] --> B["Python download"]
    B --> C["Local raw storage"]
    C --> D["Validation"]
    D --> E["Quality reports"]

    D --> F["Azure Blob SDK when enabled"]
    F --> M["Private Azure container"]
    M --> N["Verified recovery copy"]
    D --> G["Transformation and integration (DuckDB)"]
    G --> H["Curated Parquet files"]
    G --> I["Rejected records"]
    G --> E
    H --> J["DuckDB warehouse"]
    J --> K["SQL queries and dashboard"]

    C -.-> L["Post-grading review and deletion"]
    F -.-> L
    H -.-> L
    I -.-> L
```

## Follow a release

1. **Find and download.** Python checks the [source configuration](../config/sources.json) and finds the latest Madrid release. It verifies all four links, skips existing files and renames each temporary .part file only after the download finishes.
2. **Check and back up.** Each raw file must contain the required columns and at least one row. The [Azure backup](cloud.md) preserves the originals under the same release date.
3. **Clean.** DuckDB trims area names and converts IDs, prices, dates and availability flags. Missing prices stay null. An unreadable price also triggers a warning. A missing price does not invalidate a listing.
4. **Separate invalid rows.** Examples include unknown neighbourhoods, invalid capacity, duplicate listing IDs, unmatched reviews and review dates after the latest collection date. Rejected rows keep a reason. The source remains unchanged.
5. **Combine and validate.** Summarise the calendar and reviews separately before joining by listing ID. The [12 checks](../evidence/2026-09-17_integration_report.json) cover empty results, duplicates, unmatched keys and the summary row count.
6. **Load and deliver.** DuckDB commits the tables and the processed date together. [Streamlit](delivery.md) shows one successful publication at a time.
7. **Retain and review.** Keep assessment evidence through grading. Follow the [privacy checklist](privacy.md) to review local and remote copies.

| Location | Contents |
|---|---|
| `data/raw/<date>/` | Original CSV and CSV.gz files |
| `data/curated/<date>/` | Clean Parquet and one summary per listing |
| `data/rejected/<date>/` | Rejected rows with reject_reason |
| `warehouse/airbnb.duckdb` | Historical tables and load ledger |
| `logs/` and `evidence/` | Operational history and selected reports |
