import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from init_db import init_db

app = Flask(__name__)
app.secret_key = "northwind-otopark-gizli-anahtar"
DB_NAME = "northwind.db"

init_db()

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/")
def index():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        SELECT p.ProductID, p.ProductName, p.UnitPrice, p.UnitsInStock, c.CategoryName,
               (SELECT COUNT(*) FROM "Order Details" od 
                JOIN Orders o ON od.OrderID = o.OrderID 
                WHERE od.ProductID = p.ProductID AND o.ShippedDate IS NULL) AS ActiveCount
        FROM Products p
        JOIN Categories c ON p.CategoryID = c.CategoryID
        ORDER BY p.ProductID
    """)
    zones_raw = cur.fetchall()
    zones = []
    for z in zones_raw:
        total_cap = z["UnitsInStock"] + z["ActiveCount"]
        pct = int((z["ActiveCount"] / total_cap) * 100) if total_cap > 0 else 0
        zones.append({
            "ProductID": z["ProductID"],
            "ProductName": z["ProductName"],
            "CategoryName": z["CategoryName"],
            "UnitPrice": z["UnitPrice"],
            "UnitsInStock": z["UnitsInStock"],
            "ActiveCount": z["ActiveCount"],
            "TotalCap": total_cap,
            "OccupancyPct": pct
        })

    cur.execute("SELECT * FROM Customers ORDER BY CustomerID")
    customers = cur.fetchall()

    cur.execute("""
        SELECT o.OrderID, o.ShipName AS Plaka, o.OrderDate,
               c.ContactName AS Surucu, c.CompanyName AS Tip,
               p.ProductName AS Blok, cat.CategoryName AS AracTipi, od.UnitPrice
        FROM Orders o
        JOIN Customers c ON o.CustomerID = c.CustomerID
        JOIN "Order Details" od ON o.OrderID = od.OrderID
        JOIN Products p ON od.ProductID = p.ProductID
        JOIN Categories cat ON p.CategoryID = cat.CategoryID
        WHERE o.ShippedDate IS NULL
        ORDER BY o.OrderID DESC
    """)
    active_cars_raw = cur.fetchall()
    now = datetime.now()
    active_cars = []
    for car in active_cars_raw:
        entry_dt = datetime.strptime(car["OrderDate"], "%Y-%m-%d %H:%M")
        mins = max(0, int((now - entry_dt).total_seconds() // 60))
        est_hours = max(1, (mins // 60) + (1 if mins % 60 > 0 else 0))
        est_fee = est_hours * car["UnitPrice"]
        active_cars.append({
            **dict(car),
            "ElapsedMins": mins,
            "EstHours": est_hours,
            "EstFee": est_fee
        })

    cur.execute("""
        SELECT o.OrderID, o.ShipName AS Plaka, o.OrderDate, o.ShippedDate,
               c.ContactName AS Surucu, p.ProductName AS Blok,
               od.Quantity AS Saat, od.UnitPrice, (od.UnitPrice * od.Quantity) AS ToplamUcret
        FROM Orders o
        JOIN Customers c ON o.CustomerID = c.CustomerID
        JOIN "Order Details" od ON o.OrderID = od.OrderID
        JOIN Products p ON od.ProductID = p.ProductID
        WHERE o.ShippedDate IS NOT NULL
        ORDER BY o.OrderID DESC
        LIMIT 25
    """)
    history = cur.fetchall()

    total_free = sum(z["UnitsInStock"] for z in zones)
    total_cap_all = sum(z["TotalCap"] for z in zones)
    active_count = len(active_cars)
    total_revenue = sum(h["ToplamUcret"] for h in history)

    conn.close()
    return render_template(
        "index.html",
        zones=zones,
        customers=customers,
        active_cars=active_cars,
        history=history,
        total_free=total_free,
        total_cap_all=total_cap_all,
        active_count=active_count,
        total_revenue=total_revenue,
    )

@app.route("/add", methods=["POST"])
def add_car():
    plate = request.form.get("plate", "").strip().upper()
    customer_id = request.form.get("customer_id")
    product_id = int(request.form.get("product_id"))
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    if not plate:
        flash("Lütfen geçerli bir plaka girin.", "danger")
        return redirect(url_for("index"))

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT UnitPrice, UnitsInStock FROM Products WHERE ProductID = ?", (product_id,))
    product = cur.fetchone()

    if product and product["UnitsInStock"] > 0:
        cur.execute(
            "INSERT INTO Orders (CustomerID, OrderDate, ShippedDate, ShipName) VALUES (?, ?, NULL, ?)",
            (customer_id, now, plate),
        )
        order_id = cur.lastrowid
        cur.execute(
            'INSERT INTO "Order Details" (OrderID, ProductID, UnitPrice, Quantity) VALUES (?, ?, ?, ?)',
            (order_id, product_id, product["UnitPrice"], 1),
        )
        cur.execute(
            "UPDATE Products SET UnitsInStock = UnitsInStock - 1 WHERE ProductID = ?",
            (product_id,),
        )
        conn.commit()
        flash(f"{plate} plakalı araç otoparka başarıyla alındı.", "success")
    else:
        flash("Seçilen blokta boş yer kalmadı!", "warning")

    conn.close()
    return redirect(url_for("index"))

@app.route("/checkout/<int:order_id>", methods=["POST"])
def checkout(order_id):
    now = datetime.now()
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT o.ShipName, o.OrderDate, od.ProductID, od.UnitPrice
        FROM Orders o
        JOIN "Order Details" od ON o.OrderID = od.OrderID
        WHERE o.OrderID = ? AND o.ShippedDate IS NULL
    """, (order_id,))
    row = cur.fetchone()

    if row:
        entry_dt = datetime.strptime(row["OrderDate"], "%Y-%m-%d %H:%M")
        hours = max(1, int((now - entry_dt).total_seconds() // 3600) + 1)
        total_fee = hours * row["UnitPrice"]
        cur.execute(
            "UPDATE Orders SET ShippedDate = ? WHERE OrderID = ?",
            (now.strftime("%Y-%m-%d %H:%M"), order_id),
        )
        cur.execute(
            'UPDATE "Order Details" SET Quantity = ? WHERE OrderID = ?',
            (hours, order_id),
        )
        cur.execute(
            "UPDATE Products SET UnitsInStock = UnitsInStock + 1 WHERE ProductID = ?",
            (row["ProductID"],),
        )
        conn.commit()
        flash(f"{row['ShipName']} çıkışı yapıldı. Tahsilat: {total_fee:.2f} ₺ ({hours} saat)", "info")

    conn.close()
    return redirect(url_for("index"))

@app.route("/delete/<int:order_id>", methods=["POST"])
def delete_order(order_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT o.ShipName, o.ShippedDate, od.ProductID
        FROM Orders o
        JOIN "Order Details" od ON o.OrderID = od.OrderID
        WHERE o.OrderID = ?
    """, (order_id,))
    row = cur.fetchone()

    if row:
        if row["ShippedDate"] is None:
            cur.execute("UPDATE Products SET UnitsInStock = UnitsInStock + 1 WHERE ProductID = ?", (row["ProductID"],))
        cur.execute('DELETE FROM "Order Details" WHERE OrderID = ?', (order_id,))
        cur.execute("DELETE FROM Orders WHERE OrderID = ?", (order_id,))
        conn.commit()
        flash(f"{row['ShipName']} kaydı silindi.", "secondary")

    conn.close()
    return redirect(url_for("index"))

@app.route("/customers/add", methods=["POST"])
def add_customer():
    cid = request.form.get("customer_id", "").strip().upper()[:10]
    company = request.form.get("company_name", "Bireysel Abone").strip()
    contact = request.form.get("contact_name", "").strip()
    phone = request.form.get("phone", "").strip()

    if not cid or not contact:
        flash("Abone Kodu ve Sürücü Adı zorunludur.", "danger")
        return redirect(url_for("index"))

    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO Customers (CustomerID, CompanyName, ContactName, Phone) VALUES (?, ?, ?, ?)",
            (cid, company, contact, phone),
        )
        conn.commit()
        flash(f"{contact} ({cid}) abone olarak eklendi.", "success")
    except sqlite3.IntegrityError:
        flash(f"'{cid}' kodu zaten kullanılıyor, farklı bir kod deneyin.", "warning")
    finally:
        conn.close()

    return redirect(url_for("index"))

@app.route("/zones/update/<int:product_id>", methods=["POST"])
def update_zone(product_id):
    new_price = float(request.form.get("unit_price", 50))
    new_stock = int(request.form.get("units_in_stock", 10))
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "UPDATE Products SET UnitPrice = ?, UnitsInStock = ? WHERE ProductID = ?",
        (new_price, new_stock, product_id),
    )
    conn.commit()
    conn.close()
    flash("Park alanı ücreti ve boş kapasitesi güncellendi.", "success")
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)