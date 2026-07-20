"""Snowflake Bronze loading and BI publication assets."""
import re
from dagster import AssetCheckResult, Backoff, ResourceParam, RetryPolicy, asset, asset_check
from src.resources.settings import Settings
from src.resources.snowflake import SnowflakeResource


RETRY = RetryPolicy(max_retries=3, delay=2, backoff=Backoff.EXPONENTIAL)


def _identifier(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value): raise ValueError(f"Unsafe SQL identifier: {value}")
    return value.upper()


def _qualified_identifier(value: str) -> str:
    parts = value.split(".")
    if len(parts) != 3 or any(
        not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", part) for part in parts
    ):
        raise ValueError("Snowflake procedure must be a three-part identifier.")
    return ".".join(part.upper() for part in parts)


@asset(retry_policy=RETRY)
def snowflake_bronze_load(upload_split_files: list[str], snowflake: SnowflakeResource, settings: ResourceParam[Settings]) -> dict:
    """Call the team-owned Snowflake procedure that loads split files into Bronze."""
    database, schema = _identifier(settings.snowflake_database), _identifier(settings.snowflake_schema)
    procedure = _qualified_identifier(settings.snowflake_bronze_procedure)
    procedure_result = snowflake.execute(f"CALL {procedure}()")
    tables = [
        "BRONZE_CLOTHING_RAW",
        "BRONZE_ELECTRONICS_RAW",
        "BRONZE_HEALTH_RAW",
        "BRONZE_HOME_RAW",
        "BRONZE_SPORTS_RAW",
    ]
    table_counts = {
        table: snowflake.execute(f"SELECT COUNT(*) FROM {database}.{schema}.{table}")[0][0]
        for table in tables
    }
    return {
        "rows_loaded": sum(table_counts.values()),
        "table_counts": table_counts,
        "files_requested": len(upload_split_files),
        "procedure": procedure,
        "procedure_result": str(procedure_result[0][0]) if procedure_result else "completed",
    }

@asset_check(asset=snowflake_bronze_load)
def bronze_load_check(snowflake_bronze_load: dict) -> AssetCheckResult:
    return AssetCheckResult(passed=snowflake_bronze_load["rows_loaded"] > 0, metadata=snowflake_bronze_load)
