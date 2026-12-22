"""Read one successful publication at a time in a short read-only session."""

import duckdb
from pipeline.utils import WAREHOUSE_FILE


def snapshots(path=WAREHOUSE_FILE):
    with duckdb.connect(str(path), read_only=True) as db:
        return [
            r[0].isoformat()
            for r in db.execute(
                "SELECT snapshot_date FROM processed_snapshots WHERE status='success' ORDER BY 1 DESC"
            ).fetchall()
        ]


def read(snapshot, path=WAREHOUSE_FILE):
    with duckdb.connect(str(path), read_only=True) as db:
        db.execute("SET VARIABLE snap=CAST(? AS DATE)", [snapshot])
        db.execute(
            """
            CREATE TEMP VIEW homes AS
            SELECT listing_id, district, neighbourhood, room_type, price
            FROM dim_listing JOIN dim_neighbourhood USING(neighbourhood_key)
            WHERE snapshot_date=getvariable('snap')
        """
        )
        homes = db.execute(
            """
            WITH a AS (
                SELECT listing_id, avg(available::INT) AS availability
                FROM fact_availability WHERE snapshot_date=getvariable('snap') GROUP BY 1
            ), r AS (
                SELECT listing_id, count(*) AS reviews
                FROM fact_review WHERE snapshot_date=getvariable('snap') GROUP BY 1
            )
            SELECT district, neighbourhood, room_type, price, availability,
                   coalesce(reviews,0) AS reviews
            FROM homes LEFT JOIN a USING(listing_id) LEFT JOIN r USING(listing_id)
        """
        ).df()
        series = []
        for table, totals in [
            ("fact_availability", "sum(available::INT) AS open_days, count(*) AS days"),
            ("fact_review", "count(*) AS reviews"),
        ]:
            series.append(
                db.execute(
                    f"""
                SELECT district, neighbourhood, room_type, date_trunc('month',date) AS month,
                       {totals}
                FROM {table} JOIN homes USING(listing_id) JOIN dim_date USING(date_key)
                WHERE snapshot_date=getvariable('snap') GROUP BY ALL
            """
                ).df()
            )
        return homes, *series


def by_area(homes, area):
    return (
        homes.groupby(area)
        .agg(
            listings=("reviews", "size"),
            priced=("price", "count"),
            median=("price", "median"),
            availability=("availability", "mean"),
            reviews=("reviews", "sum"),
        )
        .sort_values("listings", ascending=False)
        .reset_index()
    )
