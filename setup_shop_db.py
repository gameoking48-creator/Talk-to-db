import sqlite3

conn = sqlite3.connect("shop.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL,
    stock INTEGER NOT NULL
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY,
    customer_name TEXT NOT NULL,
    city TEXT NOT NULL
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS orders (
    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER,
    product_id INTEGER,
    quantity INTEGER NOT NULL,
    order_date TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
)
""")

products_data = [
    (1, "Mechanical Keyboard", "Electronics", 3499.0, 25),
    (2, "Wireless Mouse", "Electronics", 1299.0, 60),
    (3, "Laptop Stand", "Accessories", 899.0, 40),
    (4, "USB-C Hub", "Accessories", 1599.0, 30),
    (5, "Noise Cancelling Headphones", "Electronics", 5999.0, 15),
    (6, "Desk Mat", "Accessories", 599.0, 80),
]

customers_data = [
    (1, "Riya Kulkarni", "Pune"),
    (2, "Arjun Mehta", "Mumbai"),
    (3, "Neha Verma", "Nagpur"),
    (4, "Siddharth Joshi", "Pune"),
    (5, "Pooja Nair", "Nashik"),
]

orders_data = [
    (1, 1, 1, "2026-12-01"),
    (1, 3, 2, "2026-12-05"),
    (2, 5, 1, "2026-12-08"),
    (3, 2, 3, "2026-12-10"),
    (4, 4, 2, "2026-12-12"),
    (5, 6, 4, "2026-12-15"),
    (2, 1, 1, "2026-12-18"),
    (4, 5, 1, "2026-12-20"),
]

cur.executemany("INSERT OR IGNORE INTO products VALUES (?, ?, ?, ?, ?)", products_data)
cur.executemany("INSERT OR IGNORE INTO customers VALUES (?, ?, ?)", customers_data)
cur.executemany("INSERT INTO orders (customer_id, product_id, quantity, order_date) VALUES (?, ?, ?, ?)", orders_data)

conn.commit()
conn.close()
print("shop.db created successfully.")