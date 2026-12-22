# Azure migration budget

West Europe, USD, public consumption rates retrieved 21 December 2026 via the [Azure Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices). Run `python evidence/refresh_prices.py` to check live meters and `python evidence/scenarios.py` to reproduce the frozen model. This models cloud processing with a local dashboard.

| Meter | Unit price |
|---|---:|
| General Block Blob v2, Hot LRS Data Stored | $0.0196 per billed GB-month |
| Hot LRS Write Operations | $0.054 per 10,000 |
| Hot Read Operations | $0.0043 per 10,000 |
| Linux Standard_D4as_v5 on demand | $0.208 per worker-hour |

One stored set includes 206,361,933 raw bytes, 71,926,912 curated bytes and 518,795,264 warehouse bytes. Use binary GiB as billed GB estimates. The migration scenario stores all three layers. The current backup only uploads raw files and reduced logs. Multiply the storage term by retained generations if volume refers to each new release.

| Factor | Rows | GiB | Workers | Worker-hours/mo | Storage $ | Requests $ | Compute $ | Total $/mo | Total $/yr |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 9,986,631 | 0.74 | 1 | 7.68 | 0.01 | 0.003 | 1.60 | 1.61 | 19.37 |
| 10 | 99,866,310 | 7.42 | 1 | 7.75 | 0.15 | 0.025 | 1.61 | 1.78 | 21.39 |
| 100 | 998,663,100 | 74.23 | 2 | 8.69 | 1.45 | 0.239 | 1.81 | 3.50 | 42.01 |
| 1,000 | 9,986,631,000 | 742.34 | 8 | 17.38 | 14.55 | 2.380 | 3.62 | 20.55 | 246.54 |
| 10,000 | 99,866,310,000 | 7,423.42 | 64 | 103.64 | 145.50 | 23.794 | 21.56 | 190.85 | 2290.19 |

The coordinator gets 15 minutes each day for 30 days. Budget two full passes per month for a publication and a replay. Each pass allows five minutes startup per worker and ten local seconds per baseline set divided by an assumed 65% efficiency. Charge all worker time even when parallel work shortens elapsed time. The 4 MiB transfer model allows two writes and four reads per block monthly plus 120 small writes and 300 reads. Annual totals use unrounded monthly values.

For initial migration, add one full upload and one verification read. At these prices this is about $0.011, $0.11, $1.11 and $11.08 in request charges at ×10 through ×10,000, plus transfer time. Budget one extra worker while uploading if the source is on a VM. A 100 Mbit/s link needs roughly 1.77 hours per 74.23 GiB and 177 hours at the largest size.

The model assumes temporary workers and same-region processing. Persistent OS disks, outbound transfers, cross-region replicas, orchestration, always-on hosting, tax and support are excluded. For sensitivity, a single 730-hour VM adds $151.84/month in compute alone. At ×10,000, halving efficiency doubles the variable processing term. Budget temporary disk space separately.
