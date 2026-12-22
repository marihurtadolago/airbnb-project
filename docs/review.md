# Submission review · 22 December 2026

Technical checklist from the course rubric, pages 3–4. Weights show the contribution of each criterion.

| Criterion | Weight | Evidence and remaining checks |
|---|---:|---|
| Dataset choice | 5% | [Four related Madrid sources](datasets.md) with grain, join rules and rationale. |
| Lifecycle | 10% | [Lifecycle diagram](lifecycle.md), [recovery](cloud.md) and [retention procedure](privacy.md). Post-grading deletion is a future manual review. |
| ETL and warehouse | 15% | [12 checks](../evidence/2026-09-17_integration_report.json), [transactional replay](../evidence/local-replay.json) and [star model](data_model.md). |
| Orchestration | 10% | [Agent](../deploy/install_launch_agent.py) and [daily flow](orchestration_plan.md). The launchd trigger was tested manually with Azure. Check the next timed run independently. |
| Monitoring | 10% | [Rules and setup](logging_alerting.md). [Slack delivery confirmed](../evidence/slack-verification-2026-12-22.json) in #pipeline-alerts. |
| Cloud via Python | 10% | [SDK](../pipeline/cloud.py) and [private storage evidence](../evidence/azure-verification-2026-12-22.json). Four recovered files matched. |
| Insights | 10% | [Interpretation](insights.md), [consumer interface](../dashboard/app.py) and [visual review](verification.md). One release limits longitudinal conclusions. |
| Documentation and diagrams | 5% | [Index](../README.md), [architecture](architecture.md), lifecycle, warehouse and scheduler diagrams. |
| Scaling | 10% | [Four scenarios](scalability.md) including transfer limits. Larger scales are projections. |
| Cloud cost | 5% | [Azure budget](cloud_costs.md) reproduced with [the calculation](../evidence/scenarios.py). The budget models a migration, not the current student account bill. |
| Consumers | 5% | [Users, grouped exports and access](delivery.md). |
| Privacy | 2.5% | [Data minimisation, residual risks and retention](privacy.md). Keep source archives and credentials private. |

## Validation

[Ten tests passed](../evidence/tests-2026-12-22.txt). See [verification](verification.md) for live checks and test prerequisites. The source ZIP excludes credentials, datasets, local logs, DuckDB and the virtual environment.

The GitHub deadline is 10 January 2027 at 23:59. Publication remains a team action.
