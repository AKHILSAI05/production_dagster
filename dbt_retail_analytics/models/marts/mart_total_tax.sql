{{ config(tags=['retail']) }}

select
  sum(
    try_to_decimal(
      nullif(regexp_replace(trim(tax_usd), '[^0-9.-]', ''), ''),
      18,
      2
    )
  ) as total_tax_usd
from {{ ref('all_categories') }}
