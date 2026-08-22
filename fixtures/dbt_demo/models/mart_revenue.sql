-- Healthy mart: exactly one row per order. Revenue = sum(amount) over orders.
with orders as (
    select * from {{ ref('stg_orders') }}
),
customers as (
    select * from {{ ref('stg_customers') }}
)
select
    o.order_id,
    o.customer_id,
    c.region,
    o.amount,
    o.amount as revenue
from orders o
left join customers c using (customer_id)
