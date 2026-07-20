"""Dagster assets that execute the deployed Snowflake Native dbt project."""

import re

from dagster import AssetCheckResult, Backoff, ResourceParam, RetryPolicy, asset, asset_check

from src.resources.settings import Settings
from src.resources.snowflake import SnowflakeResource


RETRY = RetryPolicy(max_retries=3, delay=2, backoff=Backoff.EXPONENTIAL)


def _qualified_identifier(value: str) -> str:
    """Return a safe, fully-qualified Snowflake identifier."""
    parts = value.split(".")
    if len(parts) != 3 or any(
        not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", part) for part in parts
    ):
        raise ValueError(
            "PIPELINE_SNOWFLAKE_DBT_PROJECT must be a three-part identifier, "
            "for example INTERNS_PROJECT_DB.SILVER.STAR_SCHEMA_PROJECT."
        )
    return ".".join(part.upper() for part in parts)


def _run_native_dbt(
    snowflake: SnowflakeResource, settings: Settings, selector: str
) -> dict:
    """Execute selected dbt models in the deployed Snowflake dbt project."""
    project = _qualified_identifier(settings.snowflake_dbt_project)
    if not re.fullmatch(r"[A-Za-z0-9_:+,./-]+", selector):
        raise ValueError("Snowflake Native dbt selector contains unsupported characters.")
    rows = snowflake.execute(
        f"EXECUTE DBT PROJECT {project} ARGS = 'build --select {selector}'"
    )
    if not rows or rows[0][0] is not True:
        error = rows[0][1] if rows and len(rows[0]) > 1 else "No result returned"
        raise RuntimeError(f"Snowflake Native dbt failed for {selector}: {error}")

    stdout = str(rows[0][2]) if len(rows[0]) > 2 and rows[0][2] is not None else ""
    return {
        "project": project,
        "selector": selector,
        "success": True,
        "output": stdout[-4000:],
    }


@asset(retry_policy=RETRY)
def dbt_silver(
    snowflake_bronze_load: dict,
    snowflake: SnowflakeResource,
    settings: ResourceParam[Settings],
) -> dict:
    """Build staging and Silver models in Snowflake Native dbt."""
    return _run_native_dbt(snowflake, settings, settings.snowflake_dbt_silver_selector)


@asset(retry_policy=RETRY)
def dbt_gold(
    dbt_silver: dict,
    snowflake: SnowflakeResource,
    settings: ResourceParam[Settings],
) -> dict:
    """Build Gold dimensions and fact models in Snowflake Native dbt."""
    return _run_native_dbt(snowflake, settings, settings.snowflake_dbt_gold_selector)


@asset_check(asset=dbt_silver)
def silver_model_check(dbt_silver: dict) -> AssetCheckResult:
    return AssetCheckResult(passed=dbt_silver["success"], metadata=dbt_silver)


@asset_check(asset=dbt_gold)
def gold_model_check(dbt_gold: dict) -> AssetCheckResult:
    return AssetCheckResult(passed=dbt_gold["success"], metadata=dbt_gold)
