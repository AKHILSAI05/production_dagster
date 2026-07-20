"""Dagster entry point: `dagster dev -m src.definitions`."""
import logging
import structlog
from dagster import Definitions, load_assets_from_modules
from src.assets import dbt_assets, processing_assets, s3_assets, snowflake_assets
from src.resources.s3 import S3Resource
from src.resources.settings import Settings
from src.resources.snowflake import SnowflakeResource
from src.schedules.refresh_schedule import gold_refresh_schedule
from src.sensors.s3_sensor import new_s3_file_sensor

structlog.configure(processors=[structlog.stdlib.add_log_level, structlog.processors.TimeStamper(fmt="iso"), structlog.processors.JSONRenderer()], logger_factory=structlog.stdlib.LoggerFactory())
logging.basicConfig(level=logging.INFO)
settings = Settings()
resources = {"settings": settings, "s3": S3Resource(region_name=settings.aws_region), "snowflake": SnowflakeResource(account=settings.snowflake_account, user=settings.snowflake_user, password=settings.snowflake_password, warehouse=settings.snowflake_warehouse, database=settings.snowflake_database, schema_name=settings.snowflake_schema, role=settings.snowflake_role)}
assets = load_assets_from_modules([s3_assets, processing_assets, snowflake_assets, dbt_assets])
defs = Definitions(assets=assets, resources=resources, sensors=[new_s3_file_sensor], schedules=[gold_refresh_schedule])
