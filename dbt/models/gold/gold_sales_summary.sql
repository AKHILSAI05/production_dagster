{{ config(tags=['gold']) }}

select
  order_date,
  country,
  category,
  order_status,
  count(distinct order_id) as order_count,
  sum(coalesce(quantity, 0)) as units_sold,
  sum(coalesce(total_price_usd, 0)) as gross_sales_usd,
  sum(coalesce(discount_amount_usd, 0)) as discount_usd,
  sum(coalesce(cost_usd, 0)) as cost_usd,
  sum(coalesce(profit_usd, 0)) as profit_usd,
  avg(profit_margin_percent) as average_profit_margin_percent,
  max(loaded_at) as latest_loaded_at
from {{ ref('silver_sports_orders') }}
group by 1, 2, 3, 4
