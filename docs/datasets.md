# Why these four Madrid files?

We use one [Inside Airbnb](https://insideairbnb.com/get-the-data/) release so all four files cover the same city and publication.

| Source | Grain and role | What would be lost without it |
|---|---|---|
| listings.csv.gz | One listing per publication. Room type, capacity, price and area define the population. | A denominator for comparing areas and inclusion of listings without reviews. |
| calendar.csv.gz | One listing-day per publication. Availability and minimum and maximum nights. | Temporal variation hidden by a single annual availability count. |
| reviews.csv.gz | One listing and review ID pair per publication. Keep the review date. | The history of posting activity and comparisons over a common period. |
| neighbourhoods.csv | One district and neighbourhood pair. A reference for cleaning and grouping. | A consistent way to detect unknown locations and ambiguous names. |

Join by listing ID within one release. Match district and neighbourhood together. A review ID can repeat across listings, so use both IDs. Compare releases only when more than one snapshot is available.
