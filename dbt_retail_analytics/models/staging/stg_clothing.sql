{{ config(tags=['retail']) }}
select * replace (cast(null as string) as brand)
from {{ source('bronze', 'ECOMMERCE_ORDERS_RAW') }}
where lower(category) = 'clothing'
