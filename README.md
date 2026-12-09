# Cart2Insights

# Cart2Insights: Decoding E-Commerce Performance

An end-to-end analysis of the **Olist Brazilian E-Commerce dataset** (about 100,000 orders, 2016–2018) using **Python, MySQL and Streamlit**.

The raw data is checked and cleaned in Python, loaded into MySQL, turned into order, customer and seller features, analysed with SQL and EDA, and presented in an interactive Streamlit dashboard.

---

## Objective

Answer three business questions for an online marketplace:

1. **Sales:** where does the revenue come from (categories, states, months)?
2. **Customers:** do customers come back, and how much do they spend?
3. **Delivery and reviews:** how reliable is delivery, and does it affect customer satisfaction?

---

## Tech Stack

| Layer | Tools |
|---|---|
| Data quality and cleaning | Python, pandas, NumPy |
| Database | MySQL (loaded with SQLAlchemy `to_sql`) |
| Feature engineering | pandas (`merge`, `groupby().agg()`, `.dt`) |
| SQL analysis | JOIN, GROUP BY, HAVING, subquery, CTE, window functions (RANK) |
| EDA | matplotlib |
| Dashboard | Streamlit, queries through MySQL Connector |

---

## Project Structure

```
cart2insights/
├── 02_data_quality_analysis.ipynb   # Checks on every raw table: shape, nulls, duplicates, keys
├── 03_data_cleaning.ipynb           # Cleaning decisions per table, saves cleaned CSVs
├── sql_analysis  sql file             # Connection test and loading the cleaned CSVs into MySQL
├── 04_SQL_analysis.ipynb            # Checks after loading + feature engineering
├── queries.ipynb                    # SQL analysis queries
├── 06_eda.ipynb                     # Univariate, bivariate and correlation analysis
├── app.py                           # Streamlit dashboard (6 sections)
├── features/
│   ├── order_features.csv           # one row per order
│   ├── customer_features.csv        # one row per customer
│   └── seller_features.csv          # one row per seller
└── README.md
```

> The raw Olist CSVs are not included because of their size. Download them from Kaggle: *Brazilian E-Commerce Public Dataset by Olist*.

---

## How to Run

1. Install the packages:
   ```
   pip install pandas numpy matplotlib seaborn sqlalchemy pymysql mysql-connector-python python-dotenv streamlit
   ```
2. Create a `.env` file in the project folder (it is not committed, because it holds the password):
   ```
   DB_USER=your_user
   DB_PASSWORD=your_password
   DB_HOST=127.0.0.1
   DB_PORT=3306
   DB_NAME=cart2insights
   ```
   Update the `load_dotenv(...)` path in the notebooks and `app.py` to point to your `.env`.
3. Create the `cart2insights` database and tables in MySQL, then run the notebooks in order: `02` → `03` → `mysqlconnect` → `04` → `06`.
4. Start the dashboard from a terminal:
   ```
   streamlit run app.py
   ```

---

## Methodology, Step by Step

### Step 1 · Data understanding (`02_data_quality_analysis`)
Every table was checked with `.shape`, `.info()`, `.isnull().sum()`, `.duplicated().sum()` and `.describe()` before anything was changed.

- 9 tables: 99,441 orders, 112,650 order items, 103,886 payments, 99,224 reviews, 99,441 customer records, 3,095 sellers, 71 category translations and about 1M geolocation rows.
- **`customer_id` is not a person:** there are 99,441 customer IDs but only **96,096 unique people** (`customer_unique_id`), because a new `customer_id` is created for every order.
- `orders` has one row per order. `order_items`, `order_payments` and `order_reviews` can have **several rows per order**.
- Every item's order, product and seller exists in its parent table (no orphan rows).

### Step 2 · Cleaning (`03_data_cleaning`)

| Table | Problem | Fix | Reason |
|---|---|---|---|
| All | Dates stored as text | `pd.to_datetime` | so dates can be subtracted |
| Orders | 8 orders marked delivered with no delivery date | Removed | delivery time can't be calculated |
| Order items | 4 shipping limit dates in 2020 for orders placed in 2017 | Set to NaT; those 3 orders removed | impossible dates |
| Payments | 3 `not_defined` payments, all on canceled orders | Removed | no real payment |
| Payments | 2 payments with 0 installments | Set to 1 | a payment has at least one installment |
| Payments | 9 payments of R$ 0 | Kept | real voucher use |
| Reviews | 551 orders with more than one review | Kept the latest review | one review per order |
| Reviews | Comment text mostly empty and in Portuguese | Dropped the text columns | only the score is analysed |
| Products | 610 products with no category | Filled with `unknown` | keep the products, label them honestly |
| Products | 3 categories with no English name | Kept the Portuguese name | no translation available |
| Geolocation | 261,831 exact duplicate rows; 40 points outside Brazil | Removed | repeated or wrongly placed |

### Step 3 · Loading into MySQL (`mysqlconnect`)
- The cleaned CSVs were loaded into MySQL with `df.to_sql(...)`, which needs a **SQLAlchemy** engine.
- Only child rows whose order exists were loaded (order items 112,646 → 112,638), so the foreign keys hold.
- The database password is read from `.env`, never written in the code.

### Step 4 · Checks after loading (`04_SQL_analysis`)
- 99,433 orders, but only 98,655 have items → **778 orders with no items** (603 unavailable, 165 canceled, 10 others).
- **609 unavailable orders were removed:** 603 had no items and the 6 that did were never fulfilled.
- **Payments are never joined with order items.** Both have several rows per order, so a join pairs every payment with every item and inflates revenue (an order worth R$ 120 became R$ 360 in a test).

### Step 5 · Feature engineering (`04_SQL_analysis`)

**Order level** (`order_features.csv`, 98,824 orders)

| Feature | How it is built | Why |
|---|---|---|
| `order_value` | SQL `SUM(price + freight_value)` per order, then a **left merge** onto orders | what the customer paid; the left merge keeps orders with no items, as NaN rather than 0 |
| `delivery_days` | delivered date − purchase date (`.dt.days`) | how long the customer waited |
| `delivery_delay` | delivered date − estimated date (`.dt.days`) | negative = early, positive = late |
| `is_late` | `delivery_delay > 0` → 1, else 0 | a simple flag to compare groups |

Checks on these features:
- **2,348 orders have no delivery days.** All are shipped, canceled or still processing; **no delivered order is missing**.
- **63 orders took over 100 days.** 282 orders are marked delivered on 19 Sep 2017, about twice a normal day (~133), which points to a bulk system update. They are kept, and the **median** is reported instead of the mean.

**Customer level** (`customer_features.csv`, 95,518 customers), grouped by `customer_unique_id`:
`order_count` (unique orders), `total_spend` (sum of order value), `avg_order_val` (mean), `is_repeat` (more than one order).

**Seller level** (`seller_features.csv`, 3,095 sellers), grouped by `seller_id`:
`seller_revenue` (sum of price), `seller_order_count` (unique orders), `items_sold` (number of items).

### Step 6 · SQL analysis (`queries`, `app.py`)

| Technique | Business question |
|---|---|
| JOIN + GROUP BY | Revenue and items sold by product category |
| HAVING | Sellers with more than 100 orders |
| Subquery | Customers who spent more than the average customer |
| CTE (`WITH`) | Monthly revenue trend |
| `RANK() OVER (PARTITION BY state)` | Top 3 sellers in each state |
| `DATEDIFF` + a condition | Reviews of late vs on-time orders (matches the pandas result exactly) |

### Step 7 · EDA (`06_eda`)
- **Univariate:** delivery days and order value are **right-skewed** (most values small, a long tail of large ones). Reviews cluster at 5★ with a second spike at 1★.
- **Bivariate:** the median review is **5★ for on-time orders and 1★ for late orders**.
- **Correlation with review score:** `is_late` −0.39, `delivery_days` −0.33, `delivery_delay` −0.27, `order_value` −0.04. Delivery is linked to reviews; price is not. (Delivery days, delay and `is_late` correlate about 0.6 with each other only because they are calculated from the same dates.)

### Step 8 · Dashboard (`app.py`)
Six sections, each reading live from MySQL through **MySQL Connector** (connect → cursor → execute → fetchall), with the rows turned into a DataFrame for the charts:

1. **Business Overview:** total revenue, orders, customers, sellers, average order value, average review
2. **Sales:** monthly revenue trend, revenue and items sold by category, revenue by state
3. **Customers:** customers by state, repeat vs one-time customers, top customers
4. **Sellers & Products:** top 3 sellers per state, top sellers by revenue, sellers with 100+ orders, seller ratings
5. **Delivery:** average delivery time, on-time vs late orders, delivery time by state
6. **Customer Experience:** review distribution, lowest-rated categories, reviews of late vs on-time orders

---

## Key Findings

**Business overview**
- **R$ 15.84M** revenue from **99,433** orders, **96,096** customers and **3,095** sellers.
- Average order value **R$ 160.58**; the median order is **R$ 105**, so order values are right-skewed.
- Average review score **4.09 / 5**.

**Sales**
- Revenue grew through 2017 and peaked in **November 2017** (Black Friday).
- Top categories by product revenue: **health_beauty** (R$ 1.26M), **watches_gifts** (R$ 1.20M), **bed_bath_table** (R$ 1.04M).
- **São Paulo (SP) generates 37% of revenue**; SP, RJ and MG together generate **62%**.

**Customers**
- **Only 3.1% of customers order more than once.** 92,557 customers ordered once, 2,709 twice and 252 three times or more.
- The median customer spends **R$ 108** in total.

**Sellers**
- Seller revenue is right-skewed: median **R$ 821**, mean **R$ 4,391**, top seller **R$ 229k**.
- **The top 10% of sellers earn 67% of all revenue.** 54% of sellers earned under R$ 1,000.
- More orders does not mean more revenue: the seller with the most orders (1,854) earns R$ 123k, while the top earner has 1,132 orders.

**Delivery**
- Median delivery time **10 days** (mean 12.1). A typical order arrives **12 days before** the estimated date.
- **6.8%** of delivered orders arrive late.
- Distance from São Paulo matters: median delivery is **7 days in SP** and **25 days in RR**. The late rate is **4.5% in SP** and **21% in AL**.
- In **November 2017**, the busiest month, the late rate rose to **12.4%**, almost double the average.

**Customer experience**
- **Late orders average 2.27★ vs 4.29★ for on-time orders.** The median late order gets 1★.
- Reviews drop as soon as an order is late: **4.03★** on the estimated day, **3.73★** one day late, **2.50★** four days late, about **1.7★** from eight days late.
- Lowest-rated categories (500+ reviews): **office_furniture 3.49★**, then home and furniture categories. **bed_bath_table** is a top-3 revenue category but rates only **3.90★**.

---

## Recommendations

1. **Fix late deliveries first,** starting with states far from São Paulo, where orders are almost 5× as likely to be late. A late order costs about 2 stars.
2. **Invest in retention.** 97% of customers buy only once; loyalty offers or follow-up campaigns could raise repeat purchases.
3. **Tighten delivery estimates.** Orders arrive about 12 days early, so a shorter, accurate promise could win more sales.
4. **Plan for peak season.** The late rate nearly doubled in November 2017; extra delivery capacity before Black Friday could protect reviews.
5. **Improve bulky categories.** Furniture and bed_bath_table rate lowest; better packaging and delivery there could lift reviews the most.



---

## Limitations

- Data for late 2016 and September 2018 is incomplete, so those months are left out of the trend chart.
- Product names are not available, only IDs and categories.
- Statistical hypothesis tests were not part of this submission.
