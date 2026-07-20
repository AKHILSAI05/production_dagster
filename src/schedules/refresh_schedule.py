"""Daily Gold/reporting refresh schedule."""
from dagster import AssetSelection, ScheduleDefinition
from src.assets.dbt_assets import dbt_gold

gold_refresh_schedule = ScheduleDefinition(name="gold_refresh_schedule", cron_schedule="0 6 * * *", target=AssetSelection.assets(dbt_gold), description="Rebuild Gold models at 06:00.")
