-- model: mart_revenue
-- metricguard golden scenario G2: fanout N:1 -> N:N. Fixture propositalmente errada; NAO usar em producao.
-- customer_tags tem varios tags por customer; o JOIN sem agregacao duplica pedidos
-- e infla net_revenue de 1200.00 para 2000.00 (+66.67%).
with orders as (
    select * from {{ ref('stg_orders') }}
),
customer_tags as (
    select * from {{ ref('customer_tags') }}
)
select
    o.order_id,
    o.customer_id,
    t.tag,
    o.amount,
    o.amount as revenue
from orders o
left join customer_tags t using (customer_id)
