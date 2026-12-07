-- Keep stable neighbourhood keys across snapshots.
WITH new_neighbourhoods AS (
    SELECT n.*
    FROM curated_neighbourhoods n
    ANTI JOIN dim_neighbourhood d USING (district, neighbourhood)
),
last_key AS (
    SELECT coalesce(max(neighbourhood_key), 0) AS key FROM dim_neighbourhood
)
INSERT INTO dim_neighbourhood
SELECT key + row_number() OVER (ORDER BY district, neighbourhood), district, neighbourhood
FROM new_neighbourhoods CROSS JOIN last_key;

WITH source_dates AS (
    SELECT DISTINCT date FROM curated_calendar
    UNION
    SELECT DISTINCT review_date FROM curated_reviews
),
missing_dates AS (
    SELECT d.date FROM source_dates d ANTI JOIN dim_date USING (date)
)
INSERT INTO dim_date (date_key, date, year, quarter, month, month_name,
                      day_of_week, day_name, is_weekend)
SELECT CAST(strftime(date, '%Y%m%d') AS INTEGER), date, year(date), quarter(date),
       month(date), monthname(date), isodow(date), dayname(date), isodow(date) >= 6
FROM missing_dates;

-- Update only changed rows so a forced reload does not rewrite unchanged facts.
MERGE INTO dim_listing AS target
USING (
    SELECT getvariable('snapshot_date') AS snapshot_date, l.listing_id,
           n.neighbourhood_key, l.host_id, l.room_type, l.accommodates, l.price
    FROM curated_listings l
    JOIN dim_neighbourhood n USING (district, neighbourhood)
) AS source
USING (snapshot_date, listing_id)
WHEN MATCHED AND (
    target.neighbourhood_key IS DISTINCT FROM source.neighbourhood_key
    OR target.host_id IS DISTINCT FROM source.host_id
    OR target.room_type IS DISTINCT FROM source.room_type
    OR target.accommodates IS DISTINCT FROM source.accommodates
    OR target.price IS DISTINCT FROM source.price
) THEN UPDATE
WHEN NOT MATCHED THEN INSERT
WHEN NOT MATCHED BY SOURCE AND target.snapshot_date = getvariable('snapshot_date')
    THEN DELETE;

MERGE INTO fact_availability AS target
USING (
    SELECT l.snapshot_date, c.listing_id, l.neighbourhood_key, d.date_key,
           c.available, c.minimum_nights, c.maximum_nights
    FROM curated_calendar c
    JOIN dim_listing l ON c.listing_id = l.listing_id
        AND l.snapshot_date = getvariable('snapshot_date')
    JOIN dim_date d ON c.date = d.date
) AS source
USING (snapshot_date, listing_id, date_key)
WHEN MATCHED AND (
    target.neighbourhood_key IS DISTINCT FROM source.neighbourhood_key
    OR target.available IS DISTINCT FROM source.available
    OR target.minimum_nights IS DISTINCT FROM source.minimum_nights
    OR target.maximum_nights IS DISTINCT FROM source.maximum_nights
) THEN UPDATE
WHEN NOT MATCHED THEN INSERT
WHEN NOT MATCHED BY SOURCE AND target.snapshot_date = getvariable('snapshot_date')
    THEN DELETE;

MERGE INTO fact_review AS target
USING (
    SELECT l.snapshot_date, r.listing_id, r.review_id, l.neighbourhood_key, d.date_key
    FROM curated_reviews r
    JOIN dim_listing l ON r.listing_id = l.listing_id
        AND l.snapshot_date = getvariable('snapshot_date')
    JOIN dim_date d ON r.review_date = d.date
) AS source
USING (snapshot_date, listing_id, review_id)
WHEN MATCHED AND (
    target.neighbourhood_key IS DISTINCT FROM source.neighbourhood_key
    OR target.date_key IS DISTINCT FROM source.date_key
) THEN UPDATE
WHEN NOT MATCHED THEN INSERT
WHEN NOT MATCHED BY SOURCE AND target.snapshot_date = getvariable('snapshot_date')
    THEN DELETE;
