-- model: stg_orders
-- metricguard golden scenario G4: semantic delta sem violacao de grain.
-- Receita dobra (1200 -> 2400) com order_id unico; o gate deve bloquear por METRIC_DELTA apenas.
select
    cast(order_id as bigint) as order_id,
    customer_id,
    cast(amount as double) * 2.0 as amount,
    order_date
from {{ ref('orders') }}
