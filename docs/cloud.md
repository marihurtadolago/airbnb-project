# Azure backup and recovery

The [Python SDK](../pipeline/cloud.py) stores original files and reduced run summaries in a private container. The Mac keeps DuckDB, Parquet and detailed logs. See the [live verification](../evidence/azure-verification-2026-12-22.json).

## Connect

1. Sign in with `az login`. Use an account with permission to create the private container and read and write blobs.
2. Set `AZURE_STORAGE_ACCOUNT` to the account name in the ignored .env file. Alternatively, set only `AZURE_STORAGE_CONNECTION_STRING`. Leave both empty for local operation.
3. Check `command -v az` before [installing launchd](../README.md#how-to-run). Renew expired sessions with `az login`.

## Back up and restore

Run from the project root. Choose a new recovery directory each time.

```bash
python -m pipeline.cloud 2026-09-17
python -m pipeline.cloud 2026-09-17 --restore data/recovery/2026-09-17
```

The first command validates local originals and refuses to overwrite different content. The second downloads all four files and checks SHA-256 before publishing the directory. Compare recovered files with originals if available. To rebuild missing data, put verified originals under the missing raw date and force a [controlled reload](orchestration_plan.md).

Daily runs verify backups even for existing releases. Backup failure stops a new load. A summary upload failure raises a warning after local logging.

## Local test and deployment

Start Azurite Blob on its default local port with disposable storage. Run `TEST_AZURITE=1 python -m unittest discover -s tests -v`. For manual emulator commands use only `AZURE_STORAGE_CONNECTION_STRING=UseDevelopmentStorage=true`.

A persistent VM can use [cron](../deploy/madrid.cron) with a writable local disk and one scheduler. The [container job template](../deploy/azure_job.yaml) remains an alternative. It needs a published image, identity permissions, persistent mounts and cross-host locking and durability checks before deployment.
