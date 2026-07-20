"""Typed runtime configuration loaded from environment variables."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="PIPELINE_", extra="ignore")
    source_bucket: str
    destination_bucket: str
    source_prefix: str = "incoming/"
    aws_region: str = "ap-south-1"
    local_staging_dir: Path = Path(".staging")
    chunk_size_mb: int = 100
    snowflake_account: str
    snowflake_user: str
    snowflake_password: str
    snowflake_warehouse: str
    snowflake_database: str
    snowflake_schema: str = "BRONZE"
    snowflake_role: str = "SYSADMIN"
    snowflake_storage_integration: str = ""
    snowflake_bronze_procedure: str = (
        "INTERNS_PROJECT_DB.BRONZE.LOAD_DAGSTER_PROCESSED_FILES"
    )
    snowflake_dbt_project: str = "INTERNS_PROJECT_DB.SILVER.STAR_SCHEMA_PROJECT"
    snowflake_dbt_silver_selector: str = "path:models/staging"
    snowflake_dbt_gold_selector: str = "path:models/marts/gold"
