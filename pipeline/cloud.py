"""Private, write-once Blob backup. No cloud requests without explicit settings."""

import argparse
import hashlib
import json
import os
import re
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from azure.core.exceptions import ResourceExistsError, ResourceNotFoundError
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient

from pipeline.monitoring import monitored_task
from pipeline.utils import load_config, snapshot_dirs


def enabled():
    return bool(
        os.getenv("AZURE_STORAGE_ACCOUNT")
        or os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    )


def container(create=False):
    account = os.getenv("AZURE_STORAGE_ACCOUNT")
    connection = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    if account and connection:
        raise ValueError("Choose only one Azure authentication method")
    if account and re.fullmatch("[a-z0-9]{3,24}", account):
        service = BlobServiceClient(
            f"https://{account}.blob.core.windows.net",
            credential=DefaultAzureCredential(),
        )
    elif connection:
        service = BlobServiceClient.from_connection_string(connection)
    else:
        raise ValueError("Configure a valid storage account or connection string")
    client = service.get_container_client(load_config()["azure_container"])
    if create:
        try:
            client.create_container()
        except ResourceExistsError:
            pass
    if client.get_container_properties().public_access:
        raise ValueError("Refusing to use a public container")
    return client


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def store(client, name, path):
    """Retry safely after partial uploads. Never replace different content."""
    blob = client.get_blob_client(name)
    checksum = digest(path)
    try:
        props = blob.get_blob_properties()
    except ResourceNotFoundError:
        with path.open("rb") as stream:
            blob.upload_blob(
                stream,
                overwrite=False,
                metadata={"sha256": checksum},
                validate_content=True,
            )
        props = blob.get_blob_properties()
    if props.size != path.stat().st_size or props.metadata.get("sha256") != checksum:
        raise ValueError(f"Backup conflict for {name}")
    return checksum


def names():
    return [Path(p).name for p in load_config()["files"].values()]


@monitored_task
def backup_raw(snapshot):
    client = container(create=True)
    raw = snapshot_dirs(snapshot)["raw"]
    return {
        name: store(client, f"raw/{snapshot}/{name}", raw / name) for name in names()
    }


def backup_log(run):
    """Exclude tracebacks, paths, secret-bearing URLs and rejected record values."""
    safe = {
        k: run[k]
        for k in (
            "run_id",
            "snapshot_date",
            "started_at",
            "status",
            "outcome",
            "tasks",
            "seconds",
            "failed_task",
            "warehouse_rows",
        )
        if k in run
    }
    with TemporaryDirectory() as work:
        path = Path(work) / "run.json"
        path.write_text(json.dumps(safe, sort_keys=True), encoding="utf-8")
        store(container(create=True), f"logs/{safe['run_id']}.json", path)


def restore(snapshot, destination):
    """Verify every file before publishing a new recovery directory."""
    client = container()
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=destination.parent) as work:
        folder = Path(work) / snapshot
        folder.mkdir()
        for name in names():
            blob = client.get_blob_client(f"raw/{snapshot}/{name}")
            path = folder / name
            with path.open("xb") as stream:
                blob.download_blob().readinto(stream)
            if digest(path) != blob.get_blob_properties().metadata.get("sha256"):
                raise ValueError(f"Recovery checksum mismatch for {name}")
        folder.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=date.fromisoformat)
    parser.add_argument(
        "--restore", type=Path, help="Recover to a new directory instead of uploading"
    )
    args = parser.parse_args()
    if args.restore:
        restore(str(args.snapshot), args.restore)
    else:
        from pipeline.ingestion import validate_raw

        validate_raw(str(args.snapshot))
        print(backup_raw(str(args.snapshot)))
