"""Category-based CSV splitting supplied by the retail processing team.

This module contains no Dagster code.  Keeping the business transformation here
lets the orchestration layer call a team-owned implementation through a small,
testable contract.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pandas as pd

ROWS_PER_BATCH = 100_000


def safe_filename_stem(value: str) -> str:
    """Return an S3/Snowflake-safe filename stem from an arbitrary source name."""
    normalized = re.sub(r"[^A-Za-z0-9_-]+", "_", value.strip().replace(" ", "_"))
    normalized = re.sub(r"_+", "_", normalized).strip("_-")
    return normalized or "file"


def split_csv_by_category(input_path: Path, output_directory: Path) -> list[Path]:
    """Write one CSV per non-empty category and return the created paths.

    The ``category`` column is found case-insensitively.  All source columns are
    retained, as in the supplied ``split_by_category.py`` script.
    """
    output_directory.mkdir(parents=True, exist_ok=True)
    output_paths: dict[str, Path] = {}
    written_categories: set[str] = set()
    category_column: str | None = None
    order_id_column: str | None = None

    # A 350 MB CSV can expand to several GB in a pandas DataFrame.  Processing
    # bounded batches preserves the team's category logic without that memory cost.
    for dataframe in pd.read_csv(input_path, chunksize=ROWS_PER_BATCH):
        if category_column is None:
            category_column = next(
                (column for column in dataframe.columns if str(column).strip().lower() == "category"),
                None,
            )
            if category_column is None:
                raise ValueError("The input CSV does not contain a category column.")
            order_id_column = next(
                (column for column in dataframe.columns if str(column).strip().lower() == "order_id"),
                None,
            )

        for category, category_rows in dataframe.dropna(subset=[category_column]).groupby(
            category_column, sort=False
        ):
            # A malformed unquoted newline in the source can be interpreted as a
            # separate partial row by a CSV reader.  Such rows do not contain a
            # valid business key and must never reach Snowflake Bronze.
            if order_id_column is not None:
                valid_order_ids = (
                    category_rows[order_id_column]
                    .fillna("")
                    .astype(str)
                    .str.fullmatch(r"ORD-[A-Za-z0-9]+")
                )
                category_rows = category_rows.loc[valid_order_ids]
            if category_rows.empty:
                continue
            safe_name = safe_filename_stem(str(category))
            output_path = output_paths.setdefault(
                safe_name,
                output_directory / f"{safe_filename_stem(input_path.stem)}_{safe_name}.csv",
            )
            category_rows.to_csv(
                output_path,
                mode="a" if safe_name in written_categories else "w",
                header=safe_name not in written_categories,
                index=False,
                quoting=csv.QUOTE_ALL,
                lineterminator="\n",
            )
            written_categories.add(safe_name)

    return list(output_paths.values())
