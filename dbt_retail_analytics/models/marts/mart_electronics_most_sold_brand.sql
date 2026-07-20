{{ config(tags=['retail']) }}
select brand, sum(quantity) as total_quantity_sold, sum(total_price_usd) as total_revenue
from {{ ref('stg_electronics') }} where brand is not null group by brand order by total_quantity_sold desc
