# Dagster to Snowflake Integration Guide

## Purpose

This project automates ingestion of Fernet-encrypted ecommerce files from Amazon S3 into Snowflake Bronze, Silver, and Gold layers. Dagster owns orchestration; Snowflake owns data loading and transformations; the Snowflake-hosted Streamlit project presents Gold-layer data.

## Implemented architecture

```mermaid
flowchart LR
    A["Source AWS account"] --> B["Lambda delivery"]
    B --> C["S3: interns-project-final/incoming/"]
    C --> D["Dagster sensor\n60-second polling"]
    D --> E["Download encrypted file"]
    E --> F["Fernet decrypt\nstatic project key"]
    F --> G["S3 raw/"]
    F --> H["Category splitter\nCSV-safe output"]
    H --> I["S3 processed/"]
    I --> J["Snowflake procedure\nLOAD_DAGSTER_PROCESSED_FILES"]
    J --> K["Bronze category tables"]
    K --> L["Snowflake Native dbt\nSilver build"]
    L --> M["Snowflake Native dbt\nGold build"]
    M --> N["Snowflake Streamlit\necommerce-dashboard"]
```

## Responsibilities by platform

| Platform | Responsibility |
|---|---|
| Source AWS account | Delivers an encrypted source object through Lambda. |
| Team S3 bucket | Holds `incoming/`, `raw/`, and `processed/` objects. |
| Dagster | Detects files and coordinates all steps in the correct order. |
| Snowflake Bronze procedure | Loads processed category files into existing Bronze tables. |
| Snowflake Native dbt | Builds the team-managed Silver and Gold models. |
| Snowflake Streamlit | Reads Gold tables and displays analytics. |

## S3 layout

The deployed bucket is `interns-project-final`.

```text
s3://interns-project-final/
├── incoming/     # Only encrypted .fernet or .enc input files
├── raw/          # Decrypted original files written by Dagster
└── processed/    # Category-split CSV files written by Dagster
```

Dagster watches only `incoming/`. This prevents the sensor from treating its own `raw/` or `processed/` output as new input.

Use a unique source filename for every delivery, for example:

```text
incoming/orders_20260719_001.fernet
```

Unique names produce unique processed keys and prevent Snowflake `COPY INTO` load-history collisions.

## Dagster assets

| Order | Asset | What it does |
|---:|---|---|
| 1 | `s3_encrypted_files` | Lists new `.fernet` and `.enc` files under `incoming/`. |
| 2 | `download_files` | Downloads encrypted files to local staging. |
| 3 | `decrypt_files` | Uses the required static Fernet key; fails the run on invalid decryption. |
| 4 | `upload_raw_files` | Uploads decrypted originals to `raw/`. |
| 5 | `split_files` | Splits ecommerce data by category and produces Snowflake-safe filenames. |
| 6 | `upload_split_files` | Uploads category CSVs to `processed/`. |
| 7 | `snowflake_bronze_load` | Calls the Snowflake Bronze loader procedure and records Bronze row counts. |
| 8 | `dbt_silver` | Runs selected Silver/staging models in Snowflake Native dbt. |
| 9 | `dbt_gold` | Runs selected Gold dimension and fact models in Snowflake Native dbt. |

## Automation

### S3 sensor

`new_s3_file_sensor` runs every 60 seconds while Dagster is running. It stores an object-key and ETag cursor in Dagster instance storage.

When a new encrypted object arrives, the sensor launches a Dagster run automatically. In Dagster UI, demonstrate this from:

```text
Automation → new_s3_file_sensor → latest Tick
Runs → latest run → Launched by: new_s3_file_sensor
```

### Daily Gold refresh

`gold_refresh_schedule` is configured for 6:00 AM in the Dagster instance timezone. It runs the Gold build. The S3 sensor remains the primary trigger for full ingestion.

## Snowflake implementation

### Connection context

```text
Warehouse: WH_INTERN123
Database:  INTERNS_PROJECT_DB
Role:      DBT_DEV_ROLE_INTERN123
Bronze:    BRONZE
Silver:    SILVER
Gold:      GOLD
```

### Bronze loader

Dagster calls the team-owned stored procedure:

```sql
CALL INTERNS_PROJECT_DB.BRONZE.LOAD_DAGSTER_PROCESSED_FILES();
```

The procedure reads the Snowflake stage prefix `processed/` and loads these existing tables:

```text
BRONZE_CLOTHING_RAW
BRONZE_ELECTRONICS_RAW
BRONZE_HEALTH_RAW
BRONZE_HOME_RAW
BRONZE_SPORTS_RAW
```

### Snowflake Native dbt

The deployed Snowflake Native dbt project is:

```text
INTERNS_PROJECT_DB.SILVER.STAR_SCHEMA_PROJECT
```

Dagster executes it through Snowflake SQL, not through local `dbt build` commands:

```sql
EXECUTE DBT PROJECT INTERNS_PROJECT_DB.SILVER.STAR_SCHEMA_PROJECT
ARGS = 'build --select path:models/staging';

EXECUTE DBT PROJECT INTERNS_PROJECT_DB.SILVER.STAR_SCHEMA_PROJECT
ARGS = 'build --select path:models/marts/gold';
```

Typical Silver outputs:

```text
STG_CLOTHING, STG_ELECTRONICS, STG_HEALTH, STG_HOME, STG_SPORTS, SILVER_ORDERS
```

Typical Gold outputs:

```text
FACT_SALES, DIM_CUSTOMER, DIM_PRODUCT, DIM_DATE,
DIM_CATEGORY, DIM_COUNTRY, DIM_CITY, DIM_RATING
```

## Streamlit

The team Streamlit source is in the Snowflake Workspace project `ecommerce-dashboard`:

```text
ecommerce-dashboard/
├── .streamlit/
├── pyproject.toml
├── snowflake.yml
└── streamlit_app.py
```

Dagster does not launch the dashboard. The Streamlit application queries Gold tables directly, so it shows new data after a successful Gold build and dashboard refresh.

## Required environment settings

Use `.env` for local configuration. Never commit populated credentials.

```text
PIPELINE_SOURCE_BUCKET=interns-project-final
PIPELINE_DESTINATION_BUCKET=interns-project-final
PIPELINE_SOURCE_PREFIX=incoming/
PIPELINE_AWS_REGION=ap-south-1
PIPELINE_LOCAL_STAGING_DIR=.staging

AWS_ACCESS_KEY_ID=<dagster-local-dev-access-key>
AWS_SECRET_ACCESS_KEY=<dagster-local-dev-secret-key>

PIPELINE_SNOWFLAKE_ACCOUNT=<team-account-locator>
PIPELINE_SNOWFLAKE_USER=<team-user>
PIPELINE_SNOWFLAKE_PASSWORD=<team-password>
PIPELINE_SNOWFLAKE_WAREHOUSE=WH_INTERN123
PIPELINE_SNOWFLAKE_DATABASE=INTERNS_PROJECT_DB
PIPELINE_SNOWFLAKE_SCHEMA=BRONZE
PIPELINE_SNOWFLAKE_ROLE=DBT_DEV_ROLE_INTERN123
PIPELINE_SNOWFLAKE_STORAGE_INTEGRATION=S3_INT_INTERNS_PROJECT
PIPELINE_SNOWFLAKE_BRONZE_PROCEDURE=INTERNS_PROJECT_DB.BRONZE.LOAD_DAGSTER_PROCESSED_FILES
PIPELINE_SNOWFLAKE_DBT_PROJECT=INTERNS_PROJECT_DB.SILVER.STAR_SCHEMA_PROJECT
PIPELINE_SNOWFLAKE_DBT_SILVER_SELECTOR=path:models/staging
PIPELINE_SNOWFLAKE_DBT_GOLD_SELECTOR=path:models/marts/gold
```

## Security and access controls

The local Dagster IAM user is `dagster-local-dev`. It needs only:

- `s3:ListBucket` on the input/output bucket.
- `s3:GetObject` on `incoming/*`.
- `s3:PutObject` on `raw/*` and `processed/*`.

`S3_INT_INTERNS_PROJECT` is Snowflake's separate storage integration. It is used by Snowflake to read processed files; it is not the IAM user used by local Dagster.

The static Fernet key is required by the project specification. It must remain identical for encryption and decryption, and must never be displayed in logs, documentation, or source control.

## Connection and pre-run checks

Run this before materializing a pipeline:

```powershell
.\.venv\Scripts\python.exe .\scripts\verify_connections.py
```

It performs read-only checks for:

1. AWS identity and S3 listing under `incoming/`.
2. Snowflake login, role, warehouse, database, and schema.
3. The Native dbt project.
4. The Bronze loader procedure.

A successful result ends with:

```text
All read-only connection checks passed.
```

## How to run locally

```powershell
$env:DAGSTER_HOME = "$PWD\.dagster_home"
dagster dev -m src.definitions
```

Open `http://127.0.0.1:3000`.

For a manual test, upload a new encrypted source file under `incoming/`, then use **Catalog → Materialize all → Launch run**. For an automatic trigger demonstration, upload the file and wait for the sensor tick instead.

## How to demonstrate the solution

1. Show `incoming/` in S3 and upload a new encrypted file with a unique name.
2. Show the Dagster sensor tick under **Automation**.
3. Show the generated Dagster run under **Runs**, where it is marked as launched by `new_s3_file_sensor`.
4. Show the asset graph completing in the expected order.
5. Show S3 `raw/` and `processed/` output.
6. Show Snowflake Bronze, Silver, and Gold row counts.
7. Open the Snowflake Streamlit dashboard and show Gold-backed analytics.

## Operational notes

- Do not delete or truncate shared Bronze, Silver, or Gold tables to test ingestion.
- Use a small, uniquely named encrypted smoke-test file instead.
- Snowflake `COPY INTO` skips previously loaded staged file paths by design; use unique processed filenames for new deliveries.
- If decryption, split, Bronze load, or Native dbt fails, downstream assets do not execute.
- All current automated transformations end at Gold. Streamlit is a separate Snowflake Workspace project.
