from pathlib import Path

from dagster import build_asset_context

from src.assets.processing_assets import split_files
from src.resources.settings import Settings

def test_split_csv_by_category(tmp_path):
    source = tmp_path / "retail.csv"
    source.write_text("id,category,value\n1,Home,10\n2,Electronics,20\n3,Home,30\n")
    settings = Settings(source_bucket="a", destination_bucket="b", snowflake_account="a", snowflake_user="u", snowflake_password="p", snowflake_warehouse="w", snowflake_database="d", local_staging_dir=tmp_path, chunk_size_mb=1)

    parts = split_files(build_asset_context(), [{"path": str(source)}], settings)

    assert sorted(Path(path).name for path in parts) == ["retail_Electronics.csv", "retail_Home.csv"]
    assert (tmp_path / "split" / "retail_Home.csv").read_text().splitlines() == [
        '"id","category","value"', '"1","Home","10"', '"3","Home","30"'
    ]


def test_split_csv_without_category_preserves_header(tmp_path):
    source = tmp_path / "data.csv"; source.write_text("id,name\n1,A\n2,B\n")
    settings = Settings(source_bucket="a", destination_bucket="b", snowflake_account="a", snowflake_user="u", snowflake_password="p", snowflake_warehouse="w", snowflake_database="d", local_staging_dir=tmp_path, chunk_size_mb=1)
    parts = split_files(build_asset_context(), [{"path": str(source)}], settings)
    assert len(parts) == 1
    assert open(parts[0]).read().startswith("id,name")


def test_category_split_normalizes_unsafe_output_filename(tmp_path):
    source = tmp_path / "data 1 !.csv"
    source.write_text("id,category\n1,Home & Garden\n")
    settings = Settings(source_bucket="a", destination_bucket="b", snowflake_account="a", snowflake_user="u", snowflake_password="p", snowflake_warehouse="w", snowflake_database="d", local_staging_dir=tmp_path, chunk_size_mb=1)

    parts = split_files(build_asset_context(), [{"path": str(source)}], settings)

    assert [Path(path).name for path in parts] == ["data_1_Home_Garden.csv"]


def test_category_split_discards_rows_without_a_valid_order_id(tmp_path):
    source = tmp_path / "orders.csv"
    source.write_text(
        "order_id,category,value\nORD-ABC12,Home,10\nnot-an-order,Home,20\n"
    )
    settings = Settings(source_bucket="a", destination_bucket="b", snowflake_account="a", snowflake_user="u", snowflake_password="p", snowflake_warehouse="w", snowflake_database="d", local_staging_dir=tmp_path, chunk_size_mb=1)

    split_files(build_asset_context(), [{"path": str(source)}], settings)

    assert (tmp_path / "split" / "orders_Home.csv").read_text().splitlines() == [
        '"order_id","category","value"',
        '"ORD-ABC12","Home","10"',
    ]
