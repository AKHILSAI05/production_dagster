{{ config(tags=['retail']) }}
select payment_method, count(*) as order_count from {{ ref('all_categories') }} group by payment_method order by order_count desc
