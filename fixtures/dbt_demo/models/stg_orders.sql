select
    cast(order_id as bigint) as order_id,
    customer_id,
    cast(amount as double) as amount,
    order_date
from {{ ref('orders') }}
