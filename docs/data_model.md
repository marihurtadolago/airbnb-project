# Warehouse model

DuckDB uses a **star schema**. Facts record events or daily observations. Dimensions describe the listing, neighbourhood and day. The diagram shows the main columns.

| Table | Type | One row is… | Approx. rows per snapshot |
|---|---|---|---:|
| `fact_availability` | Fact | one listing on one calendar day | 8.4 million |
| `fact_review` | Fact | one review | 1.5 million |
| `dim_listing` | Dimension | one listing | 23,109 |
| `dim_neighbourhood` | Dimension | one neighbourhood | 128 |
| `dim_date` | Dimension | one calendar day | one per day covered |
| `processed_snapshots` | Metadata | one processed snapshot | 1 |

```mermaid
erDiagram
    dim_date ||--o{ fact_availability : "date_key"
    dim_date ||--o{ fact_review : "date_key"
    dim_neighbourhood ||--o{ fact_availability : "neighbourhood_key"
    dim_neighbourhood ||--o{ fact_review : "neighbourhood_key"
    dim_neighbourhood ||--o{ dim_listing : "neighbourhood_key"
    dim_listing ||--o{ fact_availability : "snapshot_date, listing_id"
    dim_listing ||--o{ fact_review : "snapshot_date, listing_id"

    fact_availability {
        date snapshot_date PK
        bigint listing_id PK
        int date_key PK
        smallint neighbourhood_key
        boolean available
        bigint minimum_nights
        bigint maximum_nights
    }
    fact_review {
        date snapshot_date PK
        bigint listing_id PK
        bigint review_id PK
        smallint neighbourhood_key
        int date_key
    }
    dim_listing {
        date snapshot_date PK
        bigint listing_id PK
        smallint neighbourhood_key
        bigint host_id
        varchar room_type
        int accommodates
        decimal price
    }
    dim_neighbourhood {
        smallint neighbourhood_key PK
        varchar district
        varchar neighbourhood
    }
    dim_date {
        int date_key PK
        date date
        smallint year
        tinyint month
        boolean is_weekend
        boolean is_holiday
    }
```

## Why separate facts?

One listing with three calendar days and two reviews would produce six rows if we joined both detailed tables directly. We calculate availability and review counts separately, then join the two summaries. Daily data can still be grouped by week, month or weekend.

## Keys and history

- Include `snapshot_date` when joining a listing to its facts. An earlier price remains available when a new release changes it.
- Identify availability by publication, listing and day. Identify a review by publication, listing and review ID because review IDs can repeat across listings.
- A small neighbourhood key represents the unique district and neighbourhood pair. Date keys use YYYYMMDD.
- Primary keys enforce uniqueness. The pipeline checks relationships before loading instead of declaring foreign keys. This simplifies reloads but makes validation essential.
- [The load](../sql/load_snapshot.sql) uses MERGE to reconcile one publication. The [Python transaction](../pipeline/warehouse.py) checks row totals and records success before committing.

## Why repeat the neighbourhood key?

Both facts link directly to the neighbourhood. A snowflake design would also need to join through the listing. We tested the same average availability query on 8,438,629 rows.

| Design | Joins | Median of 9 runs | Test database |
|---|---:|---:|---:|
| Snowflake | 2 | 139.5 ms | 19.1 MB |
| Star | 1 | 84.0 ms | 19.1 MB |

The query took about 40% less time. Repeating the key requires the loader to keep it consistent with the listing. See the [benchmark](../evidence/benchmark_star_vs_snowflake_2026-09-17.json) and [schema](../sql/create_tables.sql).

## Using the model

`vw_listing_summary` returns the latest successful release. [Dashboard queries](../dashboard/queries.py) let users choose a release. Avoid adding review counts across releases because a review can appear again. Holiday flags are placeholders. The internal host identifier stays out of exports. See [privacy](privacy.md).
