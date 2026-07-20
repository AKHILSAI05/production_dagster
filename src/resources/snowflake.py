"""Snowflake connection resource."""
from contextlib import contextmanager
from dagster import ConfigurableResource
import snowflake.connector


class SnowflakeResource(ConfigurableResource):
    account: str; user: str; password: str; warehouse: str; database: str; schema_name: str; role: str

    @contextmanager
    def connection(self):
        conn = snowflake.connector.connect(account=self.account, user=self.user, password=self.password, warehouse=self.warehouse, database=self.database, schema=self.schema_name, role=self.role)
        try:
            yield conn
        finally:
            conn.close()

    def execute(self, sql: str) -> list[tuple]:
        with self.connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql)
                return cursor.fetchall()
