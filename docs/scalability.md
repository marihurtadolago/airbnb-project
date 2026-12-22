# What breaks as Madrid grows?

One release contains 9,986,631 rows. Estimates assume a similar mix of records and compression.

The [local replay](../evidence/local-replay.json) measured 10.0 seconds on cached inputs, including 7.0 seconds loading a fresh warehouse. This excludes internet transfer and uses an existing local emulator copy. The estimates below scale that elapsed time linearly on one machine to expose pressure points. They are optimistic extrapolations. Sorting, uniqueness checks and transaction writes can spill to disk, and a growing history makes reconciliation more expensive.

| Scale | Source rows | Compressed input | CPU and local I/O baseline | Main risk and response |
|---|---:|---:|---:|---|
| ×10 | 99,866,310 | 2.06 GB | 100 s | CSV parsing and temporary writes. Keep DuckDB, use local SSD scratch, select columns early and partition output by snapshot. |
| ×100 | 998,663,100 | 20.64 GB | 16 min 40 s | Large window functions for duplicates. Partition by a stable hash of listing ID across workers, validate neighbourhoods once and merge per-partition counts. Keep each listing's full key together. |
| ×1,000 | 9,986,631,000 | 206.36 GB | 2 h 47 min | The projected warehouse step exceeds the current one-hour task deadline. Replace a single mutable file with partitioned Parquet and a version manifest. Parallelise scans, monitor skew, publish only after global checks. |
| ×10,000 | 99,866,310,000 | 2.06 TB | 27 h 47 min | A single run misses the daily window. Use distributed workers, incremental partitions where the source permits, compact small files and precompute area and month summaries. Serve these without scanning individual reviews. |

At a sustained 100 Mbit/s the download alone takes about 2.8 minutes, 27.5 minutes, 4.6 hours and 45.9 hours respectively, before retries. The largest scenario needs higher throughput or less transfer even with unlimited workers. Gzip limits parallel reads within one file. Stage independent files once near compute and convert them into independently readable partitions. Keep a single publisher and test row totals, unique keys, join coverage and rollback at every scale.

Before migrating, measure peak memory, disk use, bandwidth, partition sizes and slow runs. Test the worker counts in the [budget](cloud_costs.md) before committing resources.
