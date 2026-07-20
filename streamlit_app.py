"""Local Streamlit dashboard for the Dagster-published BI dataset."""
import pandas as pd
import snowflake.connector
import streamlit as st

from src.resources.settings import Settings


st.set_page_config(page_title="Pipeline Analytics", page_icon="📊", layout="wide")
st.title("Pipeline Analytics")
st.caption("Data source: Snowflake Gold reporting views published by Dagster")


@st.cache_data(ttl=60, show_spinner="Loading reporting data...")
def load_data(view_name: str) -> pd.DataFrame:
    settings = Settings()
    connection = snowflake.connector.connect(
        account=settings.snowflake_account,
        user=settings.snowflake_user,
        password=settings.snowflake_password,
        warehouse=settings.snowflake_warehouse,
        database=settings.snowflake_database,
        role=settings.snowflake_role,
    )
    try:
        return pd.read_sql(
            f"SELECT * FROM {settings.snowflake_database}.REPORTING.{view_name} ORDER BY latest_loaded_at DESC",
            connection,
        )
    finally:
        connection.close()


try:
    workforce, sales = load_data("BI_WORKFORCE_SUMMARY"), load_data("BI_SALES_SUMMARY")
except Exception as exc:
    st.error("Could not load the Snowflake reporting dataset.")
    st.exception(exc)
    st.stop()

workforce_tab, sales_tab = st.tabs(["Workforce", "Sports sales"])
with workforce_tab:
    st.metric("Employees", int(workforce["EMPLOYEE_COUNT"].sum()) if not workforce.empty else 0)
    st.subheader("Employees by department and location")
    st.bar_chart(workforce.set_index("DEPARTMENT")["EMPLOYEE_COUNT"] if not workforce.empty else pd.DataFrame())
    st.dataframe(workforce, use_container_width=True, hide_index=True)
with sales_tab:
    st.metric("Gross sales (USD)", f"${sales['GROSS_SALES_USD'].sum():,.2f}" if not sales.empty else "$0.00")
    st.subheader("Gross sales by category")
    st.bar_chart(sales.groupby("CATEGORY")["GROSS_SALES_USD"].sum() if not sales.empty else pd.DataFrame())
    st.dataframe(sales, use_container_width=True, hide_index=True)
