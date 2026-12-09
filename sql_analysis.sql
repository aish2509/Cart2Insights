USE CART2INSIGHTS;
select P.PRODUCT_CATEGORY_NAME_ENGLISH, SUM(OI.PRICE) AS REVENUE
FROM ORDER_ITEMS OI
JOIN products P ON OI.PRODUCT_ID = P.PRODUCT_ID
GROUP BY P.PRODUCT_CATEGORY_NAME_ENGLISH
ORDER BY REVENUE DESC
;

select count(distinct order_id ) as Total_orders 
from orders;

select count(distinct CUSTOMER_UNIQUE_ID ) as Total_customers 
from customers;

select count(distinct SELLER_ID ) as Total_sellers 
from sellers;


Select AVG(REVIEW_SCORE) AS AVERAGE_REVIEW_SCORE
FROM order_reviews;

WITH monthly AS(
select date_format(o.order_purchase_timestamp,'%Y-%m') as month,
	sum(oi.price+oi.freight_value) as Revenue
from orders o
join order_items oi on oi.order_id = o.order_id
where o.order_status!='unavailable'
group by month 
)
SELECT month, Revenue 
FROM MONTHLY 
ORDER BY month;

SELECT p.PRODUCT_CATEGORY_NAME_ENGLISH,count(oi.ORDER_ID) AS items_sold, sum(oi.PRICE) as revenue
FROM order_items oi
JOIN products p ON oi.PRODUCT_ID = p.PRODUCT_ID

GROUP BY PRODUCT_CATEGORY_NAME_ENGLISH
ORDER BY items_sold desc;


-- CUSTOMER STATE
select c.CUSTOMER_STATE as state, sum(oi.price+oi.freight_value) as Revenue
from order_items oi
join orders o on o.ORDER_ID=oi.ORDER_ID
join customers c on c.CUSTOMER_ID= o.CUSTOMER_ID
group by state
order by  Revenue desc
;
-- CUSTOMER SPENDING
WITH customer_spend AS (
    SELECT c.CUSTOMER_UNIQUE_ID, SUM(oi.PRICE + oi.FREIGHT_VALUE) AS total_spend
    FROM order_items oi
    JOIN orders o    ON oi.ORDER_ID = o.ORDER_ID
    JOIN customers c ON o.CUSTOMER_ID = c.CUSTOMER_ID
    GROUP BY c.CUSTOMER_UNIQUE_ID
)
SELECT CUSTOMER_UNIQUE_ID,total_spend
FROM customer_spend
WHERE total_spend > (SELECT AVG(total_spend) FROM customer_spend)
ORDER BY total_spend DESC
LIMIT 10;


select count(distinct (o.ORDER_ID)) as num_orders, o.SELLER_ID as Seller
from order_items o 
group by Seller
having num_orders>100
order by num_orders desc;


-- RANK(), top seller in each state Top 3 sellers in each state by revenue (window function: RANK)
WITH seller_rev AS (
    SELECT s.SELLER_STATE,
           s.SELLER_ID,
           SUM(oi.PRICE) AS revenue,
           RANK() OVER (PARTITION BY s.SELLER_STATE        -- restart ranking in each state
                        ORDER BY SUM(oi.PRICE) DESC) AS rnk  -- highest revenue = rank 1
    FROM order_items oi
    JOIN sellers s ON oi.SELLER_ID = s.SELLER_ID
    GROUP BY s.SELLER_STATE, s.SELLER_ID
)
SELECT *
FROM seller_rev
WHERE rnk <= 3          -- can't filter a window function directly, so the CTE first
ORDER BY SELLER_STATE, rnk;


-- customer state

SELECT c.CUSTOMER_STATE AS state, COUNT(DISTINCT c.CUSTOMER_UNIQUE_ID) AS customers
FROM customers c
GROUP BY customers
ORDER BY state DESC;

-- seller ratings
Select oi.SELLER_ID, Round(AVG(r.review_score),2) AS AVG_REVIEW_SCORE,COUNT(*) as num_reviews 
from order_items oi
join order_reviews r on r.ORDER_ID=oi.ORDER_ID
GROUP BY oi.SELLER_ID
HAVING num_reviews>50
order by AVG_REVIEW_SCORE DESC
LIMIT 10;

-- delivery performance 
SELECT c.CUSTOMER_STATE AS state,
       ROUND(AVG(DATEDIFF(o.order_delivered_customer_date , o.order_purchase_timestamp)), 1) AS avg_delivery_days
FROM orders o
JOIN customers c ON o.CUSTOMER_ID = c.CUSTOMER_ID
WHERE o.ORDER_DELIVERED_CUSTOMER_DATE IS NOT NULL
GROUP BY state
ORDER BY avg_delivery_days DESC;

 
SELECT AVG(DATEDIFF(o.order_delivered_customer_date , o.order_purchase_timestamp)) AS avg_delivery_days
FROM orders o
WHERE o.ORDER_DELIVERED_CUSTOMER_DATE IS NOT NULL;

-- delay vs reviw rating and delivery performance

SELECT DATEDIFF(o.ORDER_DELIVERED_CUSTOMER_DATE,o.ORDER_ESTIMATED_DELIVERY_DATE )>0 as is_late,
round(avg(r.review_score),3) as avg_review, count(*) as orders
from order_reviews r
join orders o on o.ORDER_ID = r.ORDER_ID
where o.ORDER_DELIVERED_CUSTOMER_DATE is NOT null
group by is_late
;



-- reveiew score distribution

select r.REVIEW_SCORE,count(*) as reviews
from order_reviews  r
group by r.review_score 
order by r.review_score DEsc 
;

-- seller revenue
select sum(price)  as revenue, seller_id
from order_items oi
group  by seller_id
order by revenue desc
limit 10;



-- reveiew category  distribution

select p.PRODUCT_CATEGORY_NAME_ENGLISH as categories, ROUND(AVG(r.review_score), 2) AS avg_review,
count(*) as reviews
from order_reviews r
join order_items oi on r.order_id = oi.order_id
join products p on p.PRODUCT_ID=oi.PRODUCT_ID
group by categories 
having reviews > 500
order by avg_review asc
;

-- ontime vs delay
SELECT DATEDIFF(o.ORDER_DELIVERED_CUSTOMER_DATE,o.ORDER_ESTIMATED_DELIVERY_DATE )>0 as is_late, count(*) as orders
    from orders o
    
    where o.ORDER_DELIVERED_CUSTOMER_DATE is NOT null
    group by is_late
;