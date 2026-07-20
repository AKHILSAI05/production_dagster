{{ config(tags=['retail']) }}
select warehouse_location as product_origin, count(*) as order_count, sum(quantity) as total_quantity_sold
from {{ ref('all_categories') }} group by warehouse_location order by total_quantity_sold desc
