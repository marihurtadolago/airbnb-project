# Who uses the data?

| Audience | Delivery | Main limitation |
|---|---|---|
| City planners | District and neighbourhood rankings | Housing pressure also requires housing stock data. |
| Tourism analysts | Monthly availability chart and grouped CSV | Blocked dates may reflect owner decisions. |
| Researchers | Publication-specific aggregates and SQL | Use one date at a time to avoid double counting. |
| Teaching staff | [Demo](demo.md), reports and offline tests | Synthetic examples test behaviour, not market trends. |

## Using the dashboard

Choose a publication, district, neighbourhood and room type. The CSV contains area, listings, known prices, median price, availability fraction and reviews. Record your filter choices with each export.

Each listing with calendar data has equal weight in the area average. The monthly chart gives equal weight to each listing-day. A missing metric means no observations. Zero reviews means no matching reviews.

Streamlit reads the local database and closes each connection after querying. Refresh after a successful load. If a write is in progress, retry after it finishes. Before sharing results externally, follow the [privacy checklist](privacy.md).
