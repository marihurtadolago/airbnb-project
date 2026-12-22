# Checkpoint 2 · 25 November 2026

This note records progress at the checkpoint. See [the current review](review.md) for later work.

## What worked

Python downloaded the four Madrid files in 13–109 seconds. DuckDB cleaned and combined them in about nine seconds on a laptop. All four files passed initial validation.

| Dataset | Valid rows |
|---|---:|
| Listings | 23,109 |
| Calendar | 8,438,629 |
| Reviews | 1,524,765 |
| Neighbourhoods | 128 |

The [integration report](../evidence/2026-09-17_integration_report.json) recorded zero rejected rows and all 12 checks passed. Broken samples also tested missing room types, unreadable prices, empty files and invalid review dates. A forced failure generated a critical alert with the failed task name.

## Design decisions

- Use DuckDB for SQL transformation and storage because one laptop handled the workload.
- Keep daily availability and individual reviews separate in a [star schema](data_model.md).
- Keep source versions by date and exclude names and review text from analytical outputs.
- Plan a daily check and alert the team after retries fail.

## Next steps identified then

Load the warehouse, connect Azure, schedule the runner, build the dashboard and document results, scaling, cost, delivery and privacy. The dashboard tool and handling of host identifiers were still open at this checkpoint.
