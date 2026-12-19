
import sqlite3

# Connect to database
conn = sqlite3.connect("clothing_store.db")
conn.execute("PRAGMA foreign_keys = ON")

# Create Categories table
conn.execute("""
CREATE TABLE IF NOT EXISTS categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name TEXT NOT NULL
)
""")

# Create Customers table
conn.execute("""
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT
)
""")

# Create Products table
conn.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    price REAL NOT NULL,
    quantity INTEGER NOT NULL,
    category_id INTEGER,
    FOREIGN KEY (category_id) REFERENCES categories(category_id)
)
""")

# Add category_id to old Products table if needed
columns = conn.execute("PRAGMA table_info(products)").fetchall()

if "category_id" not in [column[1] for column in columns]:
    conn.execute("""
    ALTER TABLE products
    ADD COLUMN category_id INTEGER REFERENCES categories(category_id)
    """)

# Create Orders table
conn.execute("""
CREATE TABLE IF NOT EXISTS orders (
    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    order_date TEXT,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
)
""")

# Create Order_Items table
conn.execute("""
CREATE TABLE IF NOT EXISTS order_items (
    order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(id)
)
""")

conn.commit()


while True:
    print("\n===== CLOTHING STORE =====")
    print("1. Add Product")
    print("2. View Products")
    print("3. Delete Product")
    print("4. Update Product")
    print("5. Search Product")
    print("6. Exit")

    choice = input("Choose an option: ")

    # Add Product
    if choice == "1":
        name = input("Enter product name: ")
        price = float(input("Enter product price: "))
        quantity = int(input("Enter quantity: "))

        conn.execute(
            "INSERT INTO products (name, price, quantity) VALUES (?, ?, ?)",
            (name, price, quantity)
        )
        conn.commit()

        print("Product added successfully!")

    # View Products
    elif choice == "2":
        products = conn.execute(
            "SELECT * FROM products"
        ).fetchall()

        if not products:
            print("No products available.")
        else:
            for product in products:
                print(product)

    # Delete Product
    elif choice == "3":
        name = input("Enter product name to delete: ")

        product = conn.execute(
            "SELECT id FROM products WHERE LOWER(name) = LOWER(?) LIMIT 1",
            (name,)
        ).fetchone()

        if product:
            conn.execute(
                "DELETE FROM products WHERE id = ?",
                (product[0],)
            )
            conn.commit()
            print("Product deleted successfully!")
        else:
            print("Product not found!")

    # Update Product
    elif choice == "4":
        name = input("Enter product name to update: ")

        product = conn.execute(
            "SELECT id FROM products WHERE LOWER(name) = LOWER(?) LIMIT 1",
            (name,)
        ).fetchone()

        if product:
            new_price = float(input("Enter new price: "))
            new_quantity = int(input("Enter new quantity: "))

            conn.execute(
                "UPDATE products SET price = ?, quantity = ? WHERE id = ?",
                (new_price, new_quantity, product[0])
            )
            conn.commit()

            print("Product updated successfully!")
        else:
            print("Product not found!")

    # Search Product
    elif choice == "5":
        name = input("Enter product name to search: ")

        product = conn.execute(
            "SELECT * FROM products WHERE LOWER(name) = LOWER(?) LIMIT 1",
            (name,)
        ).fetchone()

        if product:
            print("Product Found!")
            print(product)
        else:
            print("Product not found!")

    # Exit
    elif choice == "6":
        print("Goodbye!")
        break

    else:
        print("Invalid choice!")

conn.close()
