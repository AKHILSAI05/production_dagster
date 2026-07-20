{{ config(tags=['retail']) }}
select * from {{ ref('stg_home') }}
union all select * from {{ ref('stg_clothing') }}
union all select * from {{ ref('stg_health') }}
union all select * from {{ ref('stg_sports') }}
union all select * from {{ ref('stg_electronics') }}
