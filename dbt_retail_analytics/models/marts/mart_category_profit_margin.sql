{{ config(tags=['retail']) }}
select category, sum(profit_usd) as total_profit_usd, sum(total_price_usd) as total_revenue_usd,
  round(sum(profit_usd) / nullif(sum(total_price_usd), 0) * 100, 2) as profit_margin_percent
from {{ ref('all_categories') }} group by category order by profit_margin_percent desc
