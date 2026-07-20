{{ config(tags=['gold']) }}

select
  department,
  location,
  count(distinct employee_number) as employee_count,
  sum(coalesce(reportees_count, 0)) as total_reportees,
  avg(coalesce(reportees_count, 0)) as average_span_of_control,
  max(loaded_at) as latest_loaded_at
from {{ ref('silver_org_tree') }}
group by 1, 2
