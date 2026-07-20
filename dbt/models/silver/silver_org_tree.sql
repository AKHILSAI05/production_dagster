{{ config(tags=['silver']) }}

select
  trim(employee_number) as employee_number,
  nullif(trim(display_name), '') as display_name,
  nullif(trim(job_title), '') as job_title,
  nullif(trim(department), '') as department,
  nullif(trim(location), '') as location,
  try_to_number(reportees_count) as reportees_count,
  source_file,
  loaded_at
from {{ env_var('PIPELINE_SNOWFLAKE_DATABASE') }}.BRONZE.ORG_TREE_RAW
where nullif(trim(employee_number), '') is not null
