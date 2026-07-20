"""S3 discovery, download, raw upload, and processed upload assets."""
from pathlib import Path
import structlog
from dagster import AssetExecutionContext, Backoff, Field, ResourceParam, RetryPolicy, asset
from src.resources.s3 import S3Resource
from src.resources.settings import Settings

RETRY = RetryPolicy(max_retries=3, delay=2, backoff=Backoff.EXPONENTIAL)
log = structlog.get_logger(__name__)
ENCRYPTED_SUFFIXES = (".enc", ".fernet")

@asset(retry_policy=RETRY, config_schema={"keys": Field([str], is_required=False, default_value=[])})
def s3_encrypted_files(context: AssetExecutionContext, s3: S3Resource, settings: ResourceParam[Settings]) -> list[dict]:
    """Discover encrypted source files; run config may restrict processing to object keys."""
    selected = set(context.op_config.get("keys", []))
    files = [
        {"key": item["Key"], "etag": item["ETag"].strip('"'), "size": item["Size"]}
        for item in s3.list_objects(settings.source_bucket, settings.source_prefix)
        if item["Key"].lower().endswith(ENCRYPTED_SUFFIXES) and (not selected or item["Key"] in selected)
    ]
    log.info("source_files_discovered", count=len(files), bucket=settings.source_bucket, prefix=settings.source_prefix)
    return files

@asset(retry_policy=RETRY)
def download_files(s3_encrypted_files: list[dict], s3: S3Resource, settings: ResourceParam[Settings]) -> list[str]:
    """Download discovered encrypted objects to local staging."""
    directory = settings.local_staging_dir / "encrypted"; directory.mkdir(parents=True, exist_ok=True)
    client = s3.client(); paths: list[str] = []
    for item in s3_encrypted_files:
        path = directory / Path(item["key"]).name
        client.download_file(settings.source_bucket, item["key"], str(path)); paths.append(str(path))
    return paths

@asset(retry_policy=RETRY)
def upload_raw_files(decrypt_files: list[dict], s3: S3Resource, settings: ResourceParam[Settings]) -> list[str]:
    """Upload cleartext originals to the raw prefix."""
    client = s3.client(); paths: list[str] = []
    for item in decrypt_files:
        key = f"raw/{Path(item['path']).name}"; client.upload_file(item["path"], settings.destination_bucket, key)
        paths.append(f"s3://{settings.destination_bucket}/{key}")
    return paths

@asset(retry_policy=RETRY)
def upload_split_files(split_files: list[str], s3: S3Resource, settings: ResourceParam[Settings]) -> list[str]:
    """Upload deterministically named chunks to the processed prefix."""
    client = s3.client(); paths: list[str] = []
    for path in split_files:
        key = f"processed/{Path(path).name}"; client.upload_file(path, settings.destination_bucket, key)
        paths.append(f"s3://{settings.destination_bucket}/{key}")
    return paths
