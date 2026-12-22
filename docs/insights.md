# What the September publication shows

Inside Airbnb labels this Madrid snapshot 17 September 2026. Collection continued until 22 September. The [aggregate output](../evidence/madrid-2026-09-17.txt) is reproducible with `python -m evidence.insights`. It counts each listing once and each review once within a publication.

## Concentration and review activity

Centro has 9,545 of 23,109 listings (41.3%) and 867,583 of 1,524,765 recorded reviews (56.9%). Its share of cumulative reviews exceeds its listing share by 15.6 percentage points. Before attributing the difference to recent demand, compare listings of similar age over the same review window. Older listings have had more time to accumulate reviews.

## What a typical price hides

The median observed price is 151.00 and the mean is 208.63. High prices pull the mean upwards. Only 18,785 listings have a price, leaving 4,324 missing (18.7%). Replacing them with zero would depress both metrics. Among 16,182 entire homes, 13,561 have prices and the median is 173.63. Among 6,735 private rooms, 5,059 have prices and the median is 74.00. Differences in room mix can shift district medians. Use the room filter before comparing districts.

The parser removes a dollar symbol and separators. This operation does not establish a currency or convert exchange rates. Figures stay in the numerical units of the source pending currency confirmation.

## Calendar coverage and timing

Mean listing availability is 52.1%. Across observed listing-days, 218,756 of 716,379 days in October 2026 were advertised as available (30.5%), compared with 406,697 of 647,052 in February 2027 (62.9%). A snapshot taken closer to October may capture more blocks for that month. This comparison alone cannot establish seasonality or actual occupancy. Future snapshots should compare like-for-like lead times.

June 2026 recorded 45,440 reviews, July 38,922 and August 44,620. September 2026 is incomplete, so an apparent decline there is unreliable. Review dates describe posting activity and cannot establish stays.

See the [demo guide](demo.md) to reproduce the comparisons.
