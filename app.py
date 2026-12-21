from flask import Flask, render_template, render_template_string, request, redirect, session
import sqlite3
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
app.secret_key = "closing_store_secret_key_2026"

DATABASE = Path(__file__).with_name("clothing_store.db")


def get_connection():
    return sqlite3.connect(DATABASE)


IMAGE_MAP = {
    1: "tshirt.jpg",
    2: "jeans.jpg",
    5: "croptop.jpg",
    6: "Tank-Top.jpg",
    7: "hoodie.jpg",
    8: "Sweatshirt.jpg",
    9: "wide_leg.jpg",
    10: "leggings.jpg",
    11: "joggers.jpg",
    12: "Shorts.jpg",
    13: "skirt.jpg",
    14: "basic-tshirt.jpg",
    15: "floral-dress_.jpg",
    16: "mini_skirt.jpg",
    17: "baby-body.jpg",
    18: "kids-tshirt.jpg",
    19: "ovaroll.jpg",
    30: "kidsskirt.jpg",
    33: "men_tshirt.jpg"
}

@app.route("/")
def home():
    conn = get_connection()

    products = conn.execute("""
        SELECT products.id, products.name, products.price,
               products.quantity, categories.category_name
        FROM products
        LEFT JOIN categories
        ON products.category_id = categories.category_id
        ORDER BY products.id
    """).fetchall()

    conn.close()

    return render_template(
        "index.html",
        products=products,
        image_map=IMAGE_MAP,
        cart_count=sum(session.get("cart", {}).values()),
        favorites_count=len(session.get("favorites", []))
    )


@app.route("/add-to-cart/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    cart = session.get("cart", {})

    conn = get_connection()
    product = conn.execute(
        "SELECT quantity FROM products WHERE id = ?",
        (product_id,)
    ).fetchone()
    conn.close()

    if product and product[0] > 0:
        key = str(product_id)
        current_quantity = cart.get(key, 0)

        if current_quantity < product[0]:
            cart[key] = current_quantity + 1

    session["cart"] = cart
    session.modified = True

    return redirect(request.referrer or "/")


@app.route("/add-to-favorites/<int:product_id>", methods=["POST"])
def add_to_favorites(product_id):
    favorites = session.get("favorites", [])

    if product_id in favorites:
        favorites.remove(product_id)
    else:
        favorites.append(product_id)

    session["favorites"] = favorites
    session.modified = True

    return redirect(request.referrer or "/")


@app.route("/cart")
def cart():
    cart_items = session.get("cart", {})
    products = []
    total = 0

    conn = get_connection()

    for product_id, quantity in cart_items.items():
        product = conn.execute("""
            SELECT id, name, price, quantity
            FROM products
            WHERE id = ?
        """, (product_id,)).fetchone()

        if product:
            subtotal = product[2] * quantity
            total += subtotal
            products.append((product, quantity, subtotal))

    conn.close()

    return render_template_string("""
        <h1>My Shopping Cart 🛍️</h1>

        {% for product, quantity, subtotal in products %}
            <div class="cart-item">
                <h3>{{ product[1] }}</h3>
                <p>Price: {{ product[2] }} EGP</p>
                <p>Quantity: {{ quantity }}</p>
                <p>Subtotal: {{ subtotal }} EGP</p>

                <form action="/remove-from-cart/{{ product[0] }}" method="POST">
                    <button type="submit">Remove</button>
                </form>
            </div>
        {% else %}
            <p>Your cart is empty.</p>
        {% endfor %}

        <h2>Total: {{ total }} EGP</h2>
        <a href="/">Continue Shopping</a>
    """, products=products, total=total)


@app.route("/remove-from-cart/<int:product_id>", methods=["POST"])
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    cart.pop(str(product_id), None)

    session["cart"] = cart
    session.modified = True

    return redirect("/cart")


@app.route("/favorites")
def favorites():
    favorite_ids = session.get("favorites", [])
    products = []

    conn = get_connection()

    for product_id in favorite_ids:
        product = conn.execute("""
            SELECT id, name, price
            FROM products
            WHERE id = ?
        """, (product_id,)).fetchone()

        if product:
            products.append(product)

    conn.close()

    return render_template_string("""
        <h1>My Favorites 💗</h1>

        {% for product in products %}
            <div class="cart-item">
                <h3>{{ product[1] }}</h3>
                <p>{{ product[2] }} EGP</p>

                <form action="/add-to-favorites/{{ product[0] }}" method="POST">
                    <button type="submit">Remove from Favorites</button>
                </form>
            </div>
        {% else %}
            <p>No favorite products yet.</p>
        {% endfor %}

        <a href="/">Continue Shopping</a>
    """, products=products)


@app.route("/add-product", methods=["GET", "POST"])
def add_product():
    message = ""

    conn = get_connection()
    categories = conn.execute("""
        SELECT category_id, category_name
        FROM categories
        ORDER BY category_name
    """).fetchall()
    conn.close()

    if request.method == "POST":
        name = request.form["name"].strip()

        try:
            price = float(request.form["price"])
            quantity = int(request.form["quantity"])
            category_id = int(request.form["category_id"])

            if not name:
                message = "اكتبي اسم المنتج."

            elif price < 0 or quantity < 0:
                message = "السعر والكمية لازم يكونوا صفر أو أكبر."

            else:
                conn = get_connection()
                conn.execute("""
                    INSERT INTO products
                    (name, price, quantity, category_id)
                    VALUES (?, ?, ?, ?)
                """, (name, price, quantity, category_id))

                conn.commit()
                conn.close()

                return redirect("/")

        except ValueError:
            message = "اكتبي السعر والكمية بشكل صحيح."

    return render_template_string("""
        <h1>Add Product</h1>
        <p>{{ message }}</p>

        <form method="POST">
            Name:<br>
            <input name="name" required><br><br>

            Price:<br>
            <input type="number" name="price" min="0" step="0.01" required><br><br>

            Quantity:<br>
            <input type="number" name="quantity" min="0" required><br><br>

            Category:<br>
            <select name="category_id" required>
                {% for category in categories %}
                    <option value="{{ category[0] }}">{{ category[1] }}</option>
                {% endfor %}
            </select><br><br>

            <button type="submit">Add Product</button>
        </form>

        <a href="/">Back to Store</a>
    """, message=message, categories=categories)


@app.route("/edit-product/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):
    conn = get_connection()

    product = conn.execute("""
        SELECT name, price, quantity, category_id
        FROM products
        WHERE id = ?
    """, (product_id,)).fetchone()

    categories = conn.execute("""
        SELECT category_id, category_name
        FROM categories
    """).fetchall()

    if product is None:
        conn.close()
        return "Product not found."

    message = ""

    if request.method == "POST":
        name = request.form["name"].strip()

        try:
            price = float(request.form["price"])
            quantity = int(request.form["quantity"])
            category_id = int(request.form["category_id"])

            if not name or price < 0 or quantity < 0:
                message = "Check the entered information."

            else:
                conn.execute("""
                    UPDATE products
                    SET name = ?, price = ?, quantity = ?, category_id = ?
                    WHERE id = ?
                """, (name, price, quantity, category_id, product_id))

                conn.commit()
                conn.close()

                return redirect("/")

        except ValueError:
            message = "Invalid information."

    conn.close()

    return render_template_string("""
        <h1>Edit Product</h1>
        <p>{{ message }}</p>

        <form method="POST">
            Name:<br>
            <input name="name" value="{{ product[0] }}" required><br><br>

            Price:<br>
            <input type="number" name="price" value="{{ product[1] }}" required><br><br>

            Quantity:<br>
            <input type="number" name="quantity" value="{{ product[2] }}" required><br><br>

            Category:<br>
            <select name="category_id">
                {% for category in categories %}
                    <option value="{{ category[0] }}"
                    {% if category[0] == product[3] %}selected{% endif %}>
                        {{ category[1] }}
                    </option>
                {% endfor %}
            </select><br><br>

            <button type="submit">Save</button>
        </form>
    """, product=product, categories=categories, message=message)


@app.route("/delete-product/<int:product_id>", methods=["POST"])
def delete_product(product_id):
    conn = get_connection()

    used_in_order = conn.execute("""
        SELECT 1 FROM order_items
        WHERE product_id = ?
        LIMIT 1
    """, (product_id,)).fetchone()

    if used_in_order:
        conn.close()
        return "Cannot delete a product used in an order."

    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/search-product", methods=["GET", "POST"])
def search_product():
    products = []
    search_name = ""

    if request.method == "POST":
        search_name = request.form["name"].strip()

        conn = get_connection()
        products = conn.execute("""
            SELECT id, name, price, quantity
            FROM products
            WHERE LOWER(name) LIKE LOWER(?)
        """, ("%" + search_name + "%",)).fetchall()
        conn.close()

    return render_template_string("""
        <h1>Search Products</h1>

        <form method="POST">
            <input name="name" value="{{ search_name }}" required>
            <button type="submit">Search</button>
        </form>

        {% for p in products %}
            <p>{{ p[1] }} — {{ p[2] }} EGP — {{ p[3] }} available</p>
        {% else %}
            {% if search_name %}
                <p>No products found.</p>
            {% endif %}
        {% endfor %}

        <a href="/">Back to Store</a>
    """, products=products, search_name=search_name)


@app.route("/section/<section_name>")
def section_page(section_name):
    sections = {
        "men": "Men",
        "women": "Women",
        "kids": "Kids"
    }

    title = sections.get(section_name.lower())

    if title is None:
        return "Section not found.", 404

    conn = get_connection()

    products = conn.execute("""
        SELECT products.id, products.name, products.price,
               products.quantity, categories.category_name
        FROM products
        JOIN categories
        ON products.category_id = categories.category_id
        WHERE LOWER(categories.category_name) = LOWER(?)
        ORDER BY products.id
    """, (title,)).fetchall()

    conn.close()

    return render_template_string("""
        <h1>{{ title }} Collection</h1>

        <div class="product-grid">
            {% for p in products %}
                <div class="product-card">
                    <h2>{{ p[1] }}</h2>
                    <p>{{ p[2] }} EGP</p>
                    <p>Available: {{ p[3] }}</p>
                </div>
            {% else %}
                <p>No products available.</p>
            {% endfor %}
        </div>

        <a href="/">Back to Store</a>
    """, title=title, products=products)


@app.route("/categories")
def categories_page():
    conn = get_connection()

    categories = conn.execute("""
        SELECT category_name FROM categories
    """).fetchall()

    conn.close()

    return render_template_string("""
        <h1>Categories</h1>

        {% for category in categories %}
            <p>{{ category[0] }}</p>
        {% endfor %}

        <a href="/">Back to Store</a>
    """, categories=categories)


@app.route("/customers")
def customers_page():
    conn = get_connection()

    customers = conn.execute("""
        SELECT name, phone FROM customers
    """).fetchall()

    conn.close()

    return render_template_string("""
        <h1>Customers</h1>

        {% for name, phone in customers %}
            <p>{{ name }} — {{ phone or "Not registered" }}</p>
        {% else %}
            <p>No customers yet.</p>
        {% endfor %}

        <a href="/add-customer">Add Customer</a>
        <br>
        <a href="/">Back to Store</a>
    """, customers=customers)


@app.route("/add-customer", methods=["GET", "POST"])
def add_customer():
    message = ""

    if request.method == "POST":
        name = request.form["name"].strip()
        phone = request.form["phone"].strip()

        if not name:
            message = "Enter customer name."

        else:
            conn = get_connection()
            conn.execute("""
                INSERT INTO customers (name, phone)
                VALUES (?, ?)
            """, (name, phone))

            conn.commit()
            conn.close()

            return redirect("/customers")

    return render_template_string("""
        <h1>Add Customer</h1>
        <p>{{ message }}</p>

        <form method="POST">
            Name:<br>
            <input name="name" required><br><br>

            Phone:<br>
            <input name="phone"><br><br>

            <button type="submit">Save</button>
        </form>

        <a href="/customers">Back</a>
    """, message=message)


@app.route("/orders")
def orders_page():
    conn = get_connection()

    orders = conn.execute("""
        SELECT orders.order_id, customers.name, orders.order_date,
               products.name, order_items.quantity, products.price
        FROM orders
        JOIN customers ON orders.customer_id = customers.customer_id
        JOIN order_items ON orders.order_id = order_items.order_id
        JOIN products ON order_items.product_id = products.id
        ORDER BY orders.order_id
    """).fetchall()

    conn.close()

    return render_template_string("""
        <h1>Orders</h1>

        {% for o in orders %}
            <p>
                Order {{ o[0] }} —
                {{ o[1] }} —
                {{ o[2] }} —
                {{ o[3] }} —
                Quantity: {{ o[4] }} —
                {{ o[5] }} EGP
            </p>
        {% else %}
            <p>No orders yet.</p>
        {% endfor %}

        <a href="/add-order">Create Order</a>
        <br>
        <a href="/">Back to Store</a>
    """, orders=orders)


@app.route("/add-order", methods=["GET", "POST"])
def add_order():
    message = ""

    conn = get_connection()

    customers = conn.execute("""
        SELECT customer_id, name FROM customers ORDER BY name
    """).fetchall()

    products = conn.execute("""
        SELECT id, name, quantity FROM products ORDER BY name
    """).fetchall()

    conn.close()

    if request.method == "POST":
        try:
            customer_id = int(request.form["customer_id"])
            product_id = int(request.form["product_id"])
            quantity = int(request.form["quantity"])

            if quantity < 1:
                message = "Quantity must be at least 1."

            else:
                conn = get_connection()

                product = conn.execute("""
                    SELECT quantity FROM products WHERE id = ?
                """, (product_id,)).fetchone()

                if product is None:
                    message = "Product not found."

                elif quantity > product[0]:
                    message = "Not enough stock."

                else:
                    date = datetime.now().strftime("%Y-%m-%d %H:%M")

                    cursor = conn.execute("""
                        INSERT INTO orders (customer_id, order_date)
                        VALUES (?, ?)
                    """, (customer_id, date))

                    conn.execute("""
                        INSERT INTO order_items
                        (order_id, product_id, quantity)
                        VALUES (?, ?, ?)
                    """, (cursor.lastrowid, product_id, quantity))

                    conn.execute("""
                        UPDATE products
                        SET quantity = quantity - ?
                        WHERE id = ?
                    """, (quantity, product_id))

                    conn.commit()
                    conn.close()

                    return redirect("/orders")

                conn.close()

        except (ValueError, KeyError):
            message = "Please enter valid information."

    return render_template_string("""
        <h1>Create Order</h1>
        <p>{{ message }}</p>

        {% if customers and products %}
            <form method="POST">
                Customer:<br>
                <select name="customer_id">
                    {% for c in customers %}
                        <option value="{{ c[0] }}">{{ c[1] }}</option>
                    {% endfor %}
                </select><br><br>

                Product:<br>
                <select name="product_id">
                    {% for p in products %}
                        <option value="{{ p[0] }}">
                            {{ p[1] }} — Stock: {{ p[2] }}
                        </option>
                    {% endfor %}
                </select><br><br>

                Quantity:<br>
                <input type="number" name="quantity" min="1" required><br><br>

                <button type="submit">Save Order</button>
            </form>
        {% else %}
            <p>Add a customer and product first.</p>
        {% endif %}

        <a href="/orders">Back to Orders</a>
    """, message=message, customers=customers, products=products)


@app.route("/dashboard")
def dashboard():
    conn = get_connection()

    product_count = conn.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    customer_count = conn.execute(
        "SELECT COUNT(*) FROM customers"
    ).fetchone()[0]

    order_count = conn.execute(
        "SELECT COUNT(*) FROM orders"
    ).fetchone()[0]

    stock_count = conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) FROM products"
    ).fetchone()[0]

    sales_total = conn.execute("""
        SELECT COALESCE(SUM(order_items.quantity * products.price), 0)
        FROM order_items
        JOIN products ON order_items.product_id = products.id
    """).fetchone()[0]

    conn.close()

    return render_template_string("""
        <h1>Store Dashboard</h1>

        <p>Products: {{ product_count }}</p>
        <p>Customers: {{ customer_count }}</p>
        <p>Orders: {{ order_count }}</p>
        <p>Stock: {{ stock_count }}</p>
        <p>Sales: {{ sales_total }} EGP</p>

        <a href="/">Back to Store</a>
    """,
        product_count=product_count,
        customer_count=customer_count,
        order_count=order_count,
        stock_count=stock_count,
        sales_total=sales_total
    )


if __name__ == "__main__":
    app.run(debug=True)