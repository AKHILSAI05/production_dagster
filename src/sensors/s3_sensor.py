"""Incremental source-object sensor."""
import json
from dagster import AssetSelection, ResourceParam, RunRequest, SensorEvaluationContext, sensor
from src.assets.s3_assets import s3_encrypted_files
from src.resources.s3 import S3Resource
from src.resources.settings import Settings

@sensor(asset_selection=AssetSelection.assets(s3_encrypted_files).downstream(), minimum_interval_seconds=60)
def new_s3_file_sensor(context: SensorEvaluationContext, s3: S3Resource, settings: ResourceParam[Settings]):
    """Trigger one run for newly observed S3 object key/etag combinations."""
    previous = set(json.loads(context.cursor or "[]"))
    current = {
        f"{item['Key']}:{item['ETag'].strip(chr(34))}"
        for item in s3.list_objects(settings.source_bucket, settings.source_prefix)
        if item["Key"].lower().endswith((".enc", ".fernet"))
    }
    new = sorted(current - previous)
    context.update_cursor(json.dumps(sorted(current)))
    if not new: return
    keys = [value.rsplit(":", 1)[0] for value in new]
    yield RunRequest(run_key="|".join(new), run_config={"ops": {"s3_encrypted_files": {"config": {"keys": keys}}}})
