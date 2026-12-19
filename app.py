from flask import Flask, render_template_string, request, redirect
import sqlite3
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
DATABASE = Path(__file__).with_name("clothing_store.db")


@app.route("/")
def home():
    conn = sqlite3.connect(DATABASE)
    products = conn.execute(
        "SELECT products.id, products.name, products.price, products.quantity, categories.category_name FROM products LEFT JOIN categories ON products.category_id = categories.category_id"
    ).fetchall()
    conn.close()

    return render_template_string("""
        <h1>متجر الملابس</h1>
        <p><a href="/add-product">إضافة منتج</a></p>
        <p><a href="/search-product">البحث عن منتج</a></p>
        <ul>
        {% for p in products %}
            <li>
                {{ p[1] }} — السعر: {{ p[2] }} جنيه — الكمية: {{ p[3] }} — القسم: {{ p[4] or "غير محدد" }}
                <a href="/edit-product/{{ p[0] }}">تعديل</a>
                <form method="post" action="/delete-product/{{ p[0] }}"
                      style="display:inline"
                      onsubmit="return confirm('متأكدة إنك عايزة تحذفي المنتج؟')">
                    <button type="submit">حذف</button>
                </form>
            </li>
        {% else %}
            <li>مفيش منتجات لسه</li>
        {% endfor %}
        </ul>
        <p>Shop by section:</p>
        <p><a href="/section/Men">Men</a> | <a href="/section/Women">Women</a> | <a href="/section/Kids">Kids</a></p>
        <p><a href="/categories">كل الأقسام</a></p>
        <p><a href="/customers">العملاء</a></p>
        <p><a href="/add-customer">إضافة عميل</a></p>
        <p><a href="/orders">الطلبات</a></p>
        <p><a href="/add-order">إنشاء طلب</a></p>
        <p><a href="/dashboard">لوحة المتجر</a></p>
    """, products=products)


@app.route("/add-product", methods=["GET", "POST"])
def add_product():
    message = ""
    conn = sqlite3.connect(DATABASE)
    categories = conn.execute("SELECT category_id, category_name FROM categories ORDER BY category_name").fetchall()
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
                conn = sqlite3.connect(DATABASE)
                conn.execute(
                    "INSERT INTO products (name, price, quantity, category_id) VALUES (?, ?, ?, ?)",
                    (name, price, quantity, category_id)
                )
                conn.commit()
                conn.close()
                return redirect("/")
        except ValueError:
            message = "اختاري قسمًا واكتبي السعر والكمية كأرقام."

    return render_template_string("""
        <h1>إضافة منتج</h1><p>{{ message }}</p>
        <form method="post">
            اسم المنتج:<br><input name="name" required><br><br>
            السعر:<br><input type="number" name="price" min="0" step="0.01" required><br><br>
            الكمية:<br><input type="number" name="quantity" min="0" required><br><br>
            القسم:<br>
            <select name="category_id" required>
                {% for category in categories %}
                    <option value="{{ category[0] }}">{{ category[1] }}</option>
                {% endfor %}
            </select><br><br>
            <button type="submit">إضافة المنتج</button>
        </form><p><a href="/">الرجوع للمنتجات</a></p>
    """, message=message, categories=categories)

@app.route("/edit-product/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):
    conn = sqlite3.connect(DATABASE)
    product = conn.execute(
        "SELECT name, price, quantity, category_id FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    categories = conn.execute("SELECT category_id, category_name FROM categories ORDER BY category_name").fetchall()
    if product is None:
        conn.close()
        return "المنتج غير موجود."
    message = ""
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
                conn.execute(
                    "UPDATE products SET name = ?, price = ?, quantity = ?, category_id = ? WHERE id = ?",
                    (name, price, quantity, category_id, product_id)
                )
                conn.commit()
                conn.close()
                return redirect("/")
        except ValueError:
            message = "اختاري قسمًا واكتبي السعر والكمية كأرقام."
    conn.close()
    return render_template_string("""
        <h1>تعديل المنتج</h1><p>{{ message }}</p>
        <form method="post">
            اسم المنتج:<br><input name="name" value="{{ product[0] }}" required><br><br>
            السعر:<br><input type="number" name="price" min="0" step="0.01" value="{{ product[1] }}" required><br><br>
            الكمية:<br><input type="number" name="quantity" min="0" value="{{ product[2] }}" required><br><br>
            القسم:<br><select name="category_id" required>
                {% for category in categories %}
                    <option value="{{ category[0] }}" {% if category[0] == product[3] %}selected{% endif %}>{{ category[1] }}</option>
                {% endfor %}
            </select><br><br>
            <button type="submit">حفظ التعديل</button>
        </form><p><a href="/">الرجوع للمنتجات</a></p>
    """, product=product, categories=categories, message=message)

@app.route("/delete-product/<int:product_id>", methods=["POST"])
def delete_product(product_id):
    conn = sqlite3.connect(DATABASE)
    used_in_order = conn.execute(
        "SELECT 1 FROM order_items WHERE product_id = ? LIMIT 1",
        (product_id,)
    ).fetchone()

    if used_in_order:
        conn.close()
        return render_template_string("""
            <h1>مش ممكن نحذف المنتج</h1>
            <p>المنتج موجود في طلب محفوظ، وحذفه هيأثر على سجل الطلب.</p>
            <p><a href="/">الرجوع للمنتجات</a></p>
        """)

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
        conn = sqlite3.connect(DATABASE)
        products = conn.execute(
            """SELECT id, name, price, quantity FROM products
               WHERE LOWER(name) LIKE LOWER(?)""",
            ("%" + search_name + "%",)
        ).fetchall()
        conn.close()

    return render_template_string("""
        <h1>البحث عن منتج</h1>
        <form method="post">
            اسم المنتج:<br>
            <input name="name" value="{{ search_name }}" required>
            <button type="submit">بحث</button>
        </form>
        <ul>
        {% for p in products %}
            <li>{{ p[1] }} — السعر: {{ p[2] }} — الكمية: {{ p[3] }}
                <a href="/edit-product/{{ p[0] }}">تعديل</a>
            </li>
        {% else %}
            {% if search_name %}<li>ملقيناش المنتج ده.</li>{% endif %}
        {% endfor %}
        </ul>
        <p><a href="/">الرجوع للمنتجات</a></p>
    """, products=products, search_name=search_name)


@app.route("/section/<section_name>")
def section_page(section_name):
    sections = {
        "men": ("Men", "section-men"),
        "women": ("Women", "section-women"),
        "kids": ("Kids", "section-kids"),
    }
    section = sections.get(section_name.lower())
    if section is None:
        return "القسم غير موجود.", 404

    title, theme = section
    conn = sqlite3.connect(DATABASE)
    products = conn.execute("""
        SELECT products.name, products.price, products.quantity
        FROM products
        JOIN categories ON products.category_id = categories.category_id
        WHERE LOWER(categories.category_name) = LOWER(?)
        ORDER BY products.name
    """, (title,)).fetchall()
    conn.close()

    return render_template_string("""
        <main class="section-page {{ theme }}">
            <h1>{{ title }} Collection</h1>
            <p class="section-subtitle">Clothing Store</p>
            <div class="product-grid">
            {% for product in products %}
                <article class="product-card">
                    <div class="product-placeholder">{{ product[0] }}</div>
                    <h2>{{ product[0] }}</h2>
                    <p class="price">EGP {{ product[1] }}</p>
                    <p>In stock: {{ product[2] }}</p>
                </article>
            {% else %}
                <p>No products in this section yet.</p>
            {% endfor %}
            </div>
            <p><a href="/">Back to home</a></p>
        </main>
    """, title=title, theme=theme, products=products)

@app.route("/categories")
def categories_page():
    conn = sqlite3.connect(DATABASE)
    categories = conn.execute(
        "SELECT category_name FROM categories"
    ).fetchall()
    conn.close()

    return render_template_string("""
        <h1>الأقسام</h1>
        <ul>
        {% for category in categories %}
            <li>{{ category[0] }}</li>
        {% else %}
            <li>مفيش أقسام لسه</li>
        {% endfor %}
        </ul>
        <p><a href="/">الرجوع للمنتجات</a></p>
    """, categories=categories)


@app.route("/customers")
def customers_page():
    conn = sqlite3.connect(DATABASE)
    customers = conn.execute(
        "SELECT name, phone FROM customers"
    ).fetchall()
    conn.close()

    return render_template_string("""
        <h1>العملاء</h1>
        <p><a href="/add-customer">إضافة عميل</a></p>
        <ul>
        {% for name, phone in customers %}
            <li>{{ name }} — التليفون: {{ phone or "مش مسجل" }}</li>
        {% else %}
            <li>مفيش عملاء لسه</li>
        {% endfor %}
        </ul>
        <p><a href="/">الرجوع للمنتجات</a></p>
    """, customers=customers)


@app.route("/add-customer", methods=["GET", "POST"])
def add_customer():
    message = ""

    if request.method == "POST":
        name = request.form["name"].strip()
        phone = request.form["phone"].strip()
        if not name:
            message = "اكتبي اسم العميل."
        else:
            conn = sqlite3.connect(DATABASE)
            conn.execute(
                "INSERT INTO customers (name, phone) VALUES (?, ?)",
                (name, phone)
            )
            conn.commit()
            conn.close()
            return redirect("/customers")

    return render_template_string("""
        <h1>إضافة عميل</h1>
        <p>{{ message }}</p>
        <form method="post">
            اسم العميل:<br><input name="name" required><br><br>
            رقم التليفون:<br><input name="phone"><br><br>
            <button type="submit">إضافة العميل</button>
        </form>
        <p><a href="/customers">الرجوع للعملاء</a></p>
    """, message=message)


@app.route("/orders")
def orders_page():
    conn = sqlite3.connect(DATABASE)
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
        <h1>الطلبات</h1>
        <p><a href="/add-order">إنشاء طلب</a></p>
        <p><a href="/dashboard">لوحة المتجر</a></p>
        <ul>
        {% for o in orders %}
            <li>الطلب {{ o[0] }} — العميل: {{ o[1] }} —
                التاريخ: {{ o[2] or "غير مسجل" }} —
                المنتج: {{ o[3] }} — الكمية: {{ o[4] }} —
                السعر: {{ o[5] }} جنيه</li>
        {% else %}
            <li>مفيش طلبات لسه</li>
        {% endfor %}
        </ul>
        <p><a href="/">الرجوع للمنتجات</a></p>
    """, orders=orders)


@app.route("/add-order", methods=["GET", "POST"])
def add_order():
    message = ""
    conn = sqlite3.connect(DATABASE)
    customers = conn.execute(
        "SELECT customer_id, name FROM customers ORDER BY name"
    ).fetchall()
    products = conn.execute(
        "SELECT id, name, quantity FROM products ORDER BY name"
    ).fetchall()
    conn.close()

    if request.method == "POST":
        try:
            customer_id = int(request.form["customer_id"])
            product_id = int(request.form["product_id"])
            quantity = int(request.form["quantity"])

            if quantity < 1:
                message = "الكمية لازم تكون واحد أو أكتر."
            else:
                conn = sqlite3.connect(DATABASE)
                product = conn.execute(
                    "SELECT quantity FROM products WHERE id = ?",
                    (product_id,)
                ).fetchone()

                if product is None:
                    message = "المنتج مش موجود."
                elif quantity > product[0]:
                    message = "الكمية المطلوبة أكبر من المتاح."
                else:
                    date = datetime.now().strftime("%Y-%m-%d %H:%M")
                    cursor = conn.execute(
                        "INSERT INTO orders (customer_id, order_date) VALUES (?, ?)",
                        (customer_id, date)
                    )
                    conn.execute(
                        """INSERT INTO order_items
                           (order_id, product_id, quantity) VALUES (?, ?, ?)""",
                        (cursor.lastrowid, product_id, quantity)
                    )
                    conn.execute(
                        "UPDATE products SET quantity = quantity - ? WHERE id = ?",
                        (quantity, product_id)
                    )
                    conn.commit()
                    conn.close()
                    return redirect("/orders")

                conn.close()
        except (ValueError, KeyError):
            message = "اختاري العميل والمنتج واكتبي كمية صحيحة."

    return render_template_string("""
        <h1>إنشاء طلب</h1>
        <p>{{ message }}</p>
        {% if customers and products %}
        <form method="post">
            العميل:<br>
            <select name="customer_id">
            {% for c in customers %}
                <option value="{{ c[0] }}">{{ c[1] }}</option>
            {% endfor %}
            </select><br><br>
            المنتج:<br>
            <select name="product_id">
            {% for p in products %}
                <option value="{{ p[0] }}">{{ p[1] }} — المتاح: {{ p[2] }}</option>
            {% endfor %}
            </select><br><br>
            الكمية:<br>
            <input type="number" name="quantity" min="1" required><br><br>
            <button type="submit">حفظ الطلب</button>
        </form>
        {% else %}
            <p>سجلي عميلًا ومنتجًا أولًا.</p>
        {% endif %}
        <p><a href="/orders">الرجوع للطلبات</a></p>
    """, message=message, customers=customers, products=products)



@app.route("/dashboard")
def dashboard():
    conn = sqlite3.connect(DATABASE)
    product_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    customer_count = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    order_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    stock_count = conn.execute("SELECT COALESCE(SUM(quantity), 0) FROM products").fetchone()[0]
    sales_total = conn.execute("""
        SELECT COALESCE(SUM(order_items.quantity * products.price), 0)
        FROM order_items JOIN products ON order_items.product_id = products.id
    """).fetchone()[0]
    conn.close()
    return render_template_string("""
        <h1>Clothing Store</h1>
        <h2>Store Dashboard</h2>
        <div class="dashboard-grid">
            <div class="dashboard-card"><span>🎀</span><h3>Products</h3><strong>{{ product_count }}</strong></div>
            <div class="dashboard-card"><span>🎀</span><h3>Customers</h3><strong>{{ customer_count }}</strong></div>
            <div class="dashboard-card"><span>🎀</span><h3>Orders</h3><strong>{{ order_count }}</strong></div>
            <div class="dashboard-card"><span>🎀</span><h3>Stock</h3><strong>{{ stock_count }} items</strong></div>
            <div class="dashboard-card sales-card"><span>🎀</span><h3>Sales</h3><strong>EGP {{ sales_total }}</strong></div>
        </div>
        <p><a href="/">Back to Products</a></p>
    """, product_count=product_count, customer_count=customer_count,
       order_count=order_count, stock_count=stock_count, sales_total=sales_total)
@app.after_request
def add_page_style(response):
    if response.mimetype == "text/html":
        style = """
        <style>
    body { font-family: Tahoma, Arial, sans-serif; direction: rtl; text-align: right; background: #fff7fb; color: #46313d; max-width: 850px; margin: 35px auto; padding: 28px; line-height: 1.9; }
    body:before { content: "👗  ✨  👜  ✨  👠"; display: block; text-align: center; font-size: 30px; padding: 10px; }
    h1 { color: #a04472; text-align: center; font-size: 30px; border-bottom: 2px solid #f1c5d9; padding-bottom: 8px; }
    h2 { color: #8d5272; text-align: center; }
    a { color: #a04472; margin: 5px; text-decoration: none; font-weight: bold; }
    a:hover { color: #672e50; text-decoration: underline; }
    button { background: #b85c88; color: white; border: 0; border-radius: 18px; padding: 9px 17px; cursor: pointer; font: inherit; }
    button:hover { background: #8e3c66; }
    input, select { padding: 9px; border: 1px solid #dfabc4; border-radius: 10px; font: inherit; background: white; }
    li { margin: 12px 0; padding: 10px; background: #fff; border: 1px solid #f3d7e4; border-radius: 12px; }
            .dashboard-grid { display: grid; grid-template-columns: repeat(2, minmax(220px, 1fr)); gap: 18px; direction: ltr; }
            .dashboard-card { position: relative; text-align: center; background: white; border: 1px solid #f3d7e4; border-radius: 18px; padding: 18px; box-shadow: 0 4px 12px #e7bdd0; }
            .dashboard-card span { position: absolute; top: 8px; right: 12px; font-size: 22px; }
            .dashboard-card h3 { color: #8d5272; margin: 8px; }
            .dashboard-card strong { font-size: 24px; color: #a04472; }
            .sales-card { background: #f9e4ee; grid-column: 1 / -1; }
                    .section-page { max-width: 1000px; margin: 0 auto; padding: 24px; border-radius: 24px; }
            .section-page h1, .section-page h2 { text-align: center; }
            .section-subtitle { text-align: center; letter-spacing: 2px; }
            .product-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 18px; }
            .product-card { background: rgba(255,255,255,.88); border-radius: 18px; padding: 16px; text-align: center; box-shadow: 0 4px 14px rgba(70,49,61,.12); }
            .product-placeholder { height: 150px; border-radius: 14px; display: grid; place-items: center; background: rgba(255,255,255,.65); font-weight: bold; }
            .product-card .price { font-size: 22px; font-weight: bold; }
            .section-men { background: #f4e9d8; color: #59402f; }
            .section-men h1, .section-men h2, .section-men .price { color: #754b32; }
            .section-women { background: #fff0f7; color: #543449; }
            .section-women h1, .section-women h2, .section-women .price { color: #a04472; }
            .section-kids { background: #eff9ff; color: #34506a; }
            .section-kids h1, .section-kids h2, .section-kids .price { color: #397ca5; }
        </style>
        """
        response.set_data(style + response.get_data(as_text=True))
    return response

if __name__ == "__main__":
    app.run(debug=True)










