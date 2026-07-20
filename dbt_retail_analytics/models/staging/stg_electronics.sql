{{ config(tags=['retail']) }}
select *
from {{ source('bronze', 'ECOMMERCE_ORDERS_RAW') }}
where lower(category) = 'electronics'
