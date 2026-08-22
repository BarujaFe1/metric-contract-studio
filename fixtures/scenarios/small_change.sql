-- model: stg_orders
-- metricguard golden scenario G3: mudanca pequena dentro da tolerancia (PASS).
-- Um pedido sobe de 90.00 para 95.00: total 1200 -> 1205 (+5.00, +0.417%); dentro das tolerancias.
select
    case when cast(order_id as bigint) = 1007
         then cast(amount as double) + 5.0
         else cast(amount as double)
    end as amount,
    cast(order_id as bigint) as order_id,
    customer_id,
    order_date
from {{ ref('orders') }}
