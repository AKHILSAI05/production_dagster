{{ config(tags=['retail']) }}
with revenue_by_product as (
  select category, product_id, product_name, sum(total_price_usd) as total_revenue, sum(quantity) as total_quantity_sold
  from {{ ref('all_categories') }} group by category, product_id, product_name
), ranked as (
  select *, row_number() over (partition by category order by total_revenue desc) as rank_most_sold,
    row_number() over (partition by category order by total_revenue asc) as rank_least_sold from revenue_by_product
)
select category, product_id, product_name, total_revenue, total_quantity_sold,
  case when rank_most_sold = 1 then 'MOST_SOLD' when rank_least_sold = 1 then 'LEAST_SOLD' end as revenue_rank_flag
from ranked where rank_most_sold = 1 or rank_least_sold = 1 order by category, revenue_rank_flag
