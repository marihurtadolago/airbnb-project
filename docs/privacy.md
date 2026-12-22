# Privacy and retention

Raw listings may reveal hosts and locations. Reviews can contain names and personal comments. Combining dates and small areas can identify people even when names are removed.

## What we keep

- Reviews retain only listing ID, review ID and date after cleaning. The internal host ID stays out of exports. Review whether it is needed before the next schema change.
- Rejected records can contain IDs and original prices. Restrict them to the team.
- Keep the dashboard local. Before wider sharing, combine small groups and check whether overlapping filters can reveal individual listings.
- Keep credentials, raw archives and detailed logs out of Git. Use a private Azure container. Checksums verify integrity but do not protect identities.

## When to remove data

1. Review rejected records after warnings. Keep counts and causes, then remove unnecessary investigation copies.
2. Preview daily logs older than 30 UTC days with `python -m pipeline.retention`. After review, append `--apply` to delete only listed files. Review scheduler logs separately.
3. After grading, inventory local files, exports, archives, backups and cloud versions. Document what must stay, who approved it and when to review it again. Remove unnecessary copies and verify deletion.
4. If a secret leaks, restrict access, revoke the credential and inform the project owner. Review logs before sharing.
