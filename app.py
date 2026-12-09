import os
import pandas as pd
import streamlit as st
import mysql.connector
from dotenv import load_dotenv

# ---------- connection (MySQL Connector, as taught in Module 3) ----------
load_dotenv(r'C:\Users\Dell\OneDrive\Desktop\GuviHcl\cart2insights\.env')

@st.cache_data          # runs each query once, then reuses the result (much faster)
def q(sql):
    connection = mysql.connector.connect(
        host=os.getenv('DB_HOST'),
        port=int(os.getenv('DB_PORT')),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD'),   # read from .env, never typed in the code
        database=os.getenv('DB_NAME'),
    )
    try:
        cursor = connection.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()                      # list of tuples
        cols = [c[0] for c in cursor.description]     # column names
        # turn the rows into a DataFrame so Streamlit can chart them;
        # coerce_float converts MySQL DECIMAL values into normal numbers
        return pd.DataFrame.from_records(rows, columns=cols, coerce_float=True)
    finally:
        connection.close()                            # always close the connection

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
    st.subheader('Monthly revenue')
    m = Monthly_revenue[(Monthly_revenue['month'] >= '2017-01') & (Monthly_revenue['month'] <= '2018-08')]
    st.line_chart(m.set_index('month')['Revenue'])
    st.caption('Revenue grew steadily through 2017 and peaked in Nov 2017 (Black Friday). '
               '2016 and Sep 2018 are left out because the data for those months is incomplete.')

    Revenue_category=q('''select P.PRODUCT_CATEGORY_NAME_ENGLISH, SUM(OI.PRICE) AS REVENUE
                        FROM ORDER_ITEMS OI
                        JOIN products P ON OI.PRODUCT_ID = P.PRODUCT_ID
                        GROUP BY P.PRODUCT_CATEGORY_NAME_ENGLISH
                        ORDER BY REVENUE DESC
                        limit 10
                         ;''')
                        
    
    st.subheader('Top 10 categories by revenue')
    st.bar_chart(Revenue_category.head(10).set_index('PRODUCT_CATEGORY_NAME_ENGLISH')['REVENUE'])
    st.caption('health_beauty, watches_gifts and bed_bath_table each bring in over R$ 1M.')
    Top_selling_products=q('''SELECT p.PRODUCT_CATEGORY_NAME_ENGLISH,count(oi.ORDER_ID) AS items_sold
                            FROM order_items oi
                            JOIN products p ON oi.PRODUCT_ID = p.PRODUCT_ID
                            GROUP BY PRODUCT_CATEGORY_NAME_ENGLISH
                            ORDER BY items_sold desc
                            LIMIT 15;''')
    st.subheader('Top 15 categories by items sold')
    st.bar_chart(Top_selling_products.set_index('PRODUCT_CATEGORY_NAME_ENGLISH')['items_sold'])
    st.caption('The categories that sell the most units are largely the same as the top revenue categories.')
 
    Sales_location=q('''
                    select c.CUSTOMER_STATE as state, sum(oi.price+oi.freight_value) as Revenue
                    from order_items oi
                    join orders o on o.ORDER_ID=oi.ORDER_ID
                    join customers c on c.CUSTOMER_ID= o.CUSTOMER_ID
                    group by state
                    order by  Revenue desc''')
    st.subheader('Revenue by customer state')
    st.bar_chart(Sales_location.set_index('state')['Revenue'])
    st.caption('SP alone is about 37% of revenue. SP + RJ + MG together are over 60%.')

elif section =='Customers':
    Customer_distribution=q('''SELECT c.CUSTOMER_STATE AS state, COUNT(DISTINCT c.CUSTOMER_UNIQUE_ID) AS customers
                        FROM customers c
                        GROUP BY state
                        ORDER BY customers DESC;''')
    
    st.subheader('Customers by state')
    st.bar_chart(Customer_distribution.set_index('state')['customers'])
    st.caption('Customers are concentrated in the southeast, with SP far ahead of every other state.')

    Repeat_new_customers=q('''WITH cust_orders AS (
                      SELECT c.CUSTOMER_UNIQUE_ID, COUNT(DISTINCT o.ORDER_ID) AS order_count
                      FROM orders o
                      JOIN customers c ON o.CUSTOMER_ID = c.CUSTOMER_ID
                      WHERE o.ORDER_STATUS != 'unavailable'
                      GROUP BY c.CUSTOMER_UNIQUE_ID)
                  SELECT IF(order_count > 1, 'Repeat', 'One-time') AS customer_type,
                         COUNT(*) AS customers
                  FROM cust_orders GROUP BY customer_type''')
    st.subheader('Repeat vs one-time customers')
    st.bar_chart(Repeat_new_customers.set_index('customer_type')['customers'])
    st.caption('Only about 3% of customers ever order again. Retention is the biggest growth opportunity.')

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
    st.subheader('Top 10 customers (spending above average)')
    st.dataframe(Top_customers)
    st.caption('Uses a subquery to compare each customer with the average customer spend.')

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
    st.subheader('Top 3 sellers in each state (RANK)')
    st.dataframe(tOP_SELLERS)
    st.caption('RANK() with PARTITION BY state ranks sellers within each state by revenue.')



    Seller_revenue=q('''select sum(price)  as revenue, seller_id
from order_items oi
group  by seller_id
order by revenue desc
limit 10;''')
    st.subheader('Top 10 sellers by revenue')
    sr = Seller_revenue.copy()
    sr['seller'] = sr['seller_id'].str[:8]
    st.bar_chart(sr.set_index('seller')['revenue'])
    st.caption('Seller revenue is right-skewed: the median seller earns about R$ 821, '
               'while the top sellers earn over R$ 200k.')

    sellers_morethan100=q('''select count(distinct (o.ORDER_ID)) as num_orders, o.SELLER_ID as Seller, SUM(o.PRICE) AS revenue
From order_items o 
Group by Seller
Having num_orders>100
Order by num_orders desc;''')
    st.subheader('Sellers with more than 100 orders')
    st.metric('Sellers with 100+ orders', len(sellers_morethan100))
    st.dataframe(sellers_morethan100)
    st.caption('A small group of high-volume sellers. More orders does not always mean more revenue.')
    
    seller_ratings=q('''Select oi.SELLER_ID, Round(AVG(r.review_score),2) AS AVG_REVIEW_SCORE,COUNT(*) as num_reviews 
from order_items oi
join order_reviews r on r.ORDER_ID=oi.ORDER_ID
GROUP BY oi.SELLER_ID
HAVING num_reviews>50
order by AVG_REVIEW_SCORE DESC
LIMIT 10;''') 
    st.subheader('Top 10 sellers by rating (50+ reviews)')
    st.dataframe(seller_ratings)
 

elif section =='Delivery':
    avg_days =q(''' 
SELECT AVG(DATEDIFF(o.order_delivered_customer_date , o.order_purchase_timestamp)) AS avg_delivery_days
FROM orders o
WHERE o.ORDER_DELIVERED_CUSTOMER_DATE IS NOT NULL''').iloc[0, 0]
    st.metric('Avg delivery time', f'{avg_days:.1f} days')
    On_time_delayed =q('''SELECT DATEDIFF(o.ORDER_DELIVERED_CUSTOMER_DATE,o.ORDER_ESTIMATED_DELIVERY_DATE )>0 as is_late, count(*) as orders
    from orders o  
    where o.ORDER_DELIVERED_CUSTOMER_DATE is NOT null
    group by is_late
;''')
    st.subheader('On-time vs late deliveries')
    ot = On_time_delayed.replace({'is_late': {0: 'On time', 1: 'Late'}})
    st.bar_chart(ot.set_index('is_late')['orders'])
    st.caption('About 6.8% of delivered orders arrive late. Most arrive well before the estimated date.')
    Delivery_performance_location=q('''SELECT c.CUSTOMER_STATE AS state,
                    ROUND(AVG(DATEDIFF(o.order_delivered_customer_date , o.order_purchase_timestamp)), 1) AS avg_delivery_days
                FROM orders o
                JOIN customers c ON o.CUSTOMER_ID = c.CUSTOMER_ID
                WHERE o.ORDER_DELIVERED_CUSTOMER_DATE IS NOT NULL
                GROUP BY state
                ORDER BY avg_delivery_days DESC;
                ''')
    
    st.bar_chart(Delivery_performance_location.set_index('state')['avg_delivery_days'])
    st.caption('Delivery time grows with distance from São Paulo, where most sellers are based. '
               'Northern states wait the longest.')

elif section =='Customer Experience':
    Rev_score=q('''select r.REVIEW_SCORE,count(*) as reviews
    from order_reviews  r
    group by r.review_score 
    order by r.review_score ASC 
    ;''')
    st.subheader('Review score distribution')
    st.bar_chart(Rev_score.set_index('REVIEW_SCORE')['reviews'])
    st.caption('Most reviews are 5★, with a smaller second spike at 1★. Customers tend to be either very happy or very unhappy.')


    Rev_cat=q('''select p.PRODUCT_CATEGORY_NAME_ENGLISH as categories, ROUND(AVG(r.review_score), 2) AS avg_review,
    count(*) as reviews
    from order_reviews r
    join order_items oi on r.order_id = oi.order_id
    join products p on p.PRODUCT_ID=oi.PRODUCT_ID
    group by categories 
    having reviews > 500
    order by avg_review asc''')    
    st.subheader('Lowest-rated categories (500+ reviews)')
    st.bar_chart(Rev_cat.head(10).set_index('categories')['avg_review'])
    st.caption('Bulky home and furniture categories rate lowest, including bed_bath_table, '
               'one of the top 3 revenue categories.')

    Rat_deli_perf=q('''
    SELECT DATEDIFF(o.ORDER_DELIVERED_CUSTOMER_DATE,o.ORDER_ESTIMATED_DELIVERY_DATE )>0 as is_late,
    round(avg(r.review_score),3) as avg_review, count(*) as orders
    from order_reviews r
    join orders o on o.ORDER_ID = r.ORDER_ID
    where o.ORDER_DELIVERED_CUSTOMER_DATE is NOT null
    group by is_late
    ;''')
    st.subheader('Average review: on-time vs late')
    rd = Rat_deli_perf.replace({'is_late': {0: 'On time', 1: 'Late'}})
    st.bar_chart(rd.set_index('is_late')['avg_review'])
    st.caption('Late orders average 2.27★ vs 4.29★ on time. A late delivery costs about 2 stars.')