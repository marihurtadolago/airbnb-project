# Logs and Slack alerts

## Check a run

Start with the last line of `logs/runs.jsonl`. Find its run ID in the other logs to follow the same execution. Times use UTC.

| File | What to check |
|---|---|
| `logs/runs.jsonl` | Date, outcome, status, duration and task results |
| `logs/launchd.log` | Output from the Mac scheduler |
| `logs/pipeline_YYYY-MM-DD.log` | Detailed steps, row counts, retries and errors |
| Azure `logs/<run_id>.json` | Reduced summary without exception text or raw records |

A successful `already_loaded` check is normal. The warehouse changes only when a release is loaded or deliberately reprocessed.

## When to act

| Event | Alert and response |
|---|---|
| A required task fails after retries or times out | Critical. Inspect the failed task before rerunning. Validation failures stop immediately. |
| More than 1% of a dataset is rejected | Warning. Check reject_reason in the rejected Parquet. The valid rows continue. |
| The publication is at least 120 days old | Weekly warning. Check the source links and release date. |
| Another run holds the lock | Warning. Check whether the earlier process is still active. |
| A summary upload fails | Warning. Check Azure permissions and the local ledger. A committed load stays valid. |

The reference publication rejected zero rows. A 1% rejection rate would affect about 84,000 calendar rows. The freshness rule gives an expected quarterly release about a month of extra time. A process that never starts cannot alert on itself. Check the scheduler separately.

## Connect Slack

1. Choose #pipeline-alerts when authorising the [incoming webhook](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks/).
2. Store the URL in `ALERT_WEBHOOK_URL` in the ignored .env file. Keep it out of Git, logs and screenshots. Revoke a leaked URL.
3. Run `python -m pipeline.alerts --test` and check the channel. An empty URL leaves alerts in the local log. Delivery failures never replace the original pipeline error.

On 22 December 2026, Slack returned HTTP 200 and ok. The [test message](../evidence/slack-verification-2026-12-22.json) appeared in #pipeline-alerts with the matching timestamp. See [alert code](../pipeline/alerts.py) and [retry rules](orchestration_plan.md).
