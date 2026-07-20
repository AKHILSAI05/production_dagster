# S3 encrypted-file to Snowflake pipeline

Production-oriented Dagster assets for ingesting a fixed-key Fernet-encrypted CSV/text object from S3 (`.fernet` or `.enc`), retaining raw and processed copies, loading Snowflake Bronze, and executing Snowflake Native dbt Silver/Gold models. Streamlit queries the Gold tables directly.

## Architecture

```mermaid
flowchart LR
  A["S3 incoming/: encrypted"] --> B["Dagster S3 sensor"] --> C[Download]
  C --> D["Decrypt: one fixed Fernet key"] --> E["S3 bucket 3/raw"]
  D --> F[Split CSV/text] --> G["S3 bucket 3/processed"]
  G --> H["Snowflake Bronze COPY INTO"] --> I["Native dbt Silver"] --> J["Native dbt Gold"] --> K[Streamlit]
```

## Local development

1. Create and activate a Python 3.12 virtual environment.
2. Run `pip install -r requirements.txt`, then copy `.env.example` to `.env` and replace all values. For local S3 access, obtain an IAM access key/secret (and session token if applicable) from your AWS administrator and set the standard `AWS_*` variables in `.env`. boto3 uses them automatically.
3. Replace `PASTE_PROVIDED_KEY_HERE` in `src/utils/encryption.py` with a valid Fernet key. Generate one once with `Fernet.generate_key()` and use that identical key to encrypt every inbound file.
4. Verify with `pytest`, then start the UI with `dagster dev -m src.definitions`. Open `http://localhost:3000` and enable `new_s3_file_sensor`.

The sensor persists its S3 key/ETag cursor in Dagster instance storage and supplies only newly detected keys to the graph. Object changes receive a new ETag and are processed again.

Place encrypted source objects only under `s3://<source-bucket>/incoming/`. Dagster watches this prefix exclusively and writes its own cleartext and category-split outputs to `raw/` and `processed/` respectively. This separation prevents output files from being detected as new input.

## Deployment

Build/run with `docker compose up --build`, after creating `.env`. For AWS deployment, give the workload identity least-privilege `s3:ListBucket`, `GetObject` on bucket 2 and `PutObject` on `bucket3/raw/*`, `bucket3/processed/*`; also grant Snowflake the S3 integration and SQL privileges for schema, stage, file format, table, and reporting view creation. Run a Dagster daemon alongside the webserver for sensors and schedules in production.

`gold_refresh_schedule` runs at 06:00 in the Dagster instance timezone. It rebuilds the deployed Snowflake Native dbt Gold models.

## Snowflake Native dbt integration

Dagster does not run `dbt` from the local computer. `dbt_silver` executes the deployed Snowflake Native dbt project with selector `path:models/staging`, and `dbt_gold` executes it with `path:models/marts/gold`.

Set these values in `.env`:

```text
PIPELINE_SNOWFLAKE_DBT_PROJECT=INTERNS_PROJECT_DB.SILVER.STAR_SCHEMA_PROJECT
PIPELINE_SNOWFLAKE_DBT_SILVER_SELECTOR=path:models/staging
PIPELINE_SNOWFLAKE_DBT_GOLD_SELECTOR=path:models/marts/gold
```

The Snowflake role used by Dagster needs permission to execute this dbt project, as well as the existing warehouse, database, schema, stage, and Bronze-loading permissions.

Before the first reporting publication, an administrator must create the `REPORTING` schema and grant the Dagster role `USAGE`, `CREATE VIEW`, and `SELECT` access to the Gold source tables. Dagster deliberately does not create database schemas during a normal pipeline run.

## Streamlit dashboard

After the pipeline has produced the Gold fact and dimension tables, the Streamlit developer can query them directly. The Streamlit app is outside this Dagster pipeline's scope.

## Notes on encryption and formats

The requested static key is deliberately stored in source code; do not commit the real key. Decryption uses Fernet. A bad payload/key raises immediately, logs through Dagster, and prevents downstream assets. The supplied transformations support the `OrgTree` employee CSV and `data_Sports` orders CSV: dedicated Bronze tables retain their source columns, Silver applies safe typing, and Gold produces workforce and sales summaries. Add a similarly explicit Bronze/Silver/Gold contract for each additional source layout.

## Validation and operations

Assets carry S3 and Native dbt retry policies with exponential backoff. Native dbt errors fail their Dagster assets. The included checks verify decryption, split output, Bronze row count, and Native dbt success. Review Dagster materialization metadata/logs for counts, duration, and Snowflake rows; route Dagster event logs to your central logging platform as required.

Before enabling the sensor, test the deployed object in Snowflake with `EXECUTE DBT PROJECT INTERNS_PROJECT_DB.SILVER.STAR_SCHEMA_PROJECT ARGS = 'build';`.
