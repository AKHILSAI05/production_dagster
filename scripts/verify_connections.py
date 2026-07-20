"""Read-only connectivity checks for the Dagster pipeline configuration."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env", override=True)

from src.resources.s3 import S3Resource
from src.resources.settings import Settings
from src.resources.snowflake import SnowflakeResource


def _project_identifier(project: str) -> str:
    parts = project.split(".")
    if len(parts) != 3 or any(
        not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", part) for part in parts
    ):
        raise ValueError("PIPELINE_SNOWFLAKE_DBT_PROJECT must be a three-part identifier.")
    return ".".join(part.upper() for part in parts)


def main() -> int:
    settings = Settings()
    failures = 0

    print("Checking S3 access...")
    try:
        client = S3Resource(region_name=settings.aws_region).client()
        identity = boto3.client("sts", region_name=settings.aws_region).get_caller_identity()
        print(f"AWS identity: account={identity['Account']}, arn={identity['Arn']}")
        response = client.list_objects_v2(
            Bucket=settings.source_bucket, Prefix=settings.source_prefix, MaxKeys=1
        )
        print(
            f"S3 OK: bucket={settings.source_bucket}, prefix={settings.source_prefix}, region={settings.aws_region}, "
            f"objects_visible={response.get('KeyCount', 0)}"
        )
    except (BotoCoreError, ClientError) as exc:
        failures += 1
        print(f"S3 FAILED: {exc}")

    print("Checking Snowflake access...")
    try:
        snowflake = SnowflakeResource(
            account=settings.snowflake_account,
            user=settings.snowflake_user,
            password=settings.snowflake_password,
            warehouse=settings.snowflake_warehouse,
            database=settings.snowflake_database,
            schema_name=settings.snowflake_schema,
            role=settings.snowflake_role,
        )
        context = snowflake.execute(
            "SELECT CURRENT_ROLE(), CURRENT_WAREHOUSE(), CURRENT_DATABASE(), CURRENT_SCHEMA()"
        )[0]
        print(
            "Snowflake OK: "
            f"role={context[0]}, warehouse={context[1]}, "
            f"database={context[2]}, schema={context[3]}"
        )
        project = _project_identifier(settings.snowflake_dbt_project)
        snowflake.execute(f"DESCRIBE DBT PROJECT {project}")
        print(f"Native dbt project OK: {project}")
        procedure = _project_identifier(settings.snowflake_bronze_procedure)
        snowflake.execute(f"DESCRIBE PROCEDURE {procedure}()")
        print(f"Bronze loader procedure OK: {procedure}")
    except Exception as exc:  # Connector exceptions have several public subclasses.
        failures += 1
        print(f"Snowflake FAILED: {exc}")

    if failures:
        print("Connection check failed. Fix the reported configuration or permissions before materializing.")
        return 1
    print("All read-only connection checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
