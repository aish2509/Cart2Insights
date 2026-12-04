import os
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

# ---------- connection ----------
load_dotenv(r'C:\Users\Dell\OneDrive\Desktop\GuviHcl\cart2insights\.env')
url = URL.create(
    'mysql+pymysql',
    username=os.getenv('DB_USER'),
    password=os.getenv('DB_PASSWORD'),
    host=os.getenv('DB_HOST'),
    port=int(os.getenv('DB_PORT')),
    database=os.getenv('DB_NAME'),
)
engine = create_engine(url)

@st.cache_data          # runs each query once, then reuses the result (much faster)
def q(sql):
    return pd.read_sql(sql, engine)

# ---------- layout ----------
st.set_page_config(page_title='Cart2Insights', layout='wide')
st.title('Cart2Insights: Olist E-Commerce Dashboard')

section = st.sidebar.radio('Section', [
    'Business Overview', 'Sales', 'Customers',
    'Sellers & Products', 'Delivery', 'Customer Experience'])

# ---------- 1. Business Overview ----------
if section == 'Business Overview':
    total_rev = q('''SELECT SUM(PRICE + FREIGHT_VALUE) FROM order_items''').iloc[0, 0]
    total_orders = q('''SELECT COUNT(DISTINCT ORDER_ID) FROM orders''').iloc[0, 0]
    total_customers = q('''SELECT COUNT(DISTINCT CUSTOMER_UNIQUE_ID) FROM customers''').iloc[0, 0]
    total_sellers = q('''SELECT COUNT(DISTINCT SELLER_ID) FROM sellers''').iloc[0, 0]
    aov = q('''SELECT SUM(PRICE + FREIGHT_VALUE) / COUNT(DISTINCT ORDER_ID)
               FROM order_items''').iloc[0, 0]
    avg_review = q('''SELECT AVG(REVIEW_SCORE) FROM order_reviews''').iloc[0, 0]

    c1, c2, c3 = st.columns(3)
    c1.metric('Total Revenue', f'R$ {total_rev:,.0f}')
    c2.metric('Total Orders', f'{total_orders:,}')
    c3.metric('Avg Order Value', f'R$ {aov:,.2f}')

    c4, c5, c6 = st.columns(3)
    c4.metric('Total Customers', f'{total_customers:,}')
    c5.metric('Total Sellers', f'{total_sellers:,}')
    c6.metric('Avg Review Score', f'{avg_review:.2f} / 5')
elif section =='Sales':
    Monthly_revenue=q('''WITH monthly AS(
                        select date_format(o.order_purchase_timestamp,'%Y-%m') as month,
                            sum(oi.price+oi.freight_value) as Revenue
                        from orders o
                        join order_items oi on oi.order_id = o.order_id
                        where o.order_status!='unavailable'
                        group by month 
                        )
                        SELECT month, Revenue  
                        FROM MONTHLY 
                        ORDER BY month;''')
    Revenue_category=q('''select P.PRODUCT_CATEGORY_NAME_ENGLISH, SUM(OI.PRICE) AS REVENUE
                        FROM ORDER_ITEMS OI
                        JOIN products P ON OI.PRODUCT_ID = P.PRODUCT_ID
                        GROUP BY P.PRODUCT_CATEGORY_NAME_ENGLISH
                        ORDER BY REVENUE DESC
                        ;''')
    Top_selling_products=q('''SELECT p.PRODUCT_CATEGORY_NAME_ENGLISH,count(oi.ORDER_ID) AS items_sold
                            FROM order_items oi
                            JOIN products p ON oi.PRODUCT_ID = p.PRODUCT_ID
                            GROUP BY PRODUCT_CATEGORY_NAME_ENGLISH
                            ORDER BY items_sold desc
                            LIMIT 15;''') 
    Sales_location=q('''
                    select c.CUSTOMER_STATE as state, sum(oi.price+oi.freight_value) as Revenue
                    from order_items oi
                    join orders o on o.ORDER_ID=oi.ORDER_ID
                    join customers c on c.CUSTOMER_ID= o.CUSTOMER_ID
                    group by state
                    order by  Revenue desc''')

elif section =='Customers':
    Customer_distribution=q('''select c.CUSTOMER_STATE as state, sum(oi.price+oi.freight_value) as Revenue
        from order_items oi
        join orders o on o.ORDER_ID=oi.ORDER_ID
        join customers c on c.CUSTOMER_ID= o.CUSTOMER_ID
        group by state
        order by  Revenue desc''')
    Customer_spending=q('''WITH customer_spend AS (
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
LIMIT 10;''')
    Repeat_new_customers=q('''WITH cust_orders AS (
                      SELECT c.CUSTOMER_UNIQUE_ID, COUNT(DISTINCT o.ORDER_ID) AS order_count
                      FROM orders o
                      JOIN customers c ON o.CUSTOMER_ID = c.CUSTOMER_ID
                      WHERE o.ORDER_STATUS != 'unavailable'
                      GROUP BY c.CUSTOMER_UNIQUE_ID)
                  SELECT IF(order_count > 1, 'Repeat', 'One-time') AS customer_type,
                         COUNT(*) AS customers
                  FROM cust_orders GROUP BY customer_type''')
    Top_customers=q('''WITH customer_spend AS (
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
                LIMIT 10;''')
elif section =='Sellers & Products':
    tOP_SELLERS=q('''WITH seller_rev AS (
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
''')

    Seller_revenue
    Product_category_performance 
    Seller_ratings 
 

elif section =='Delivery':
    Avg_delivery_time 
    On-time_vs_delayed_orders 
    Delivery_performance_location 
    Delivery_delay_review_score

elif section =='Customer Experience':
Review score distribution 
Reviews by category 
Rating vs delivery performance