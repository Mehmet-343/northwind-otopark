import sqlite3
def init_db():
    conn = sqlite3.connect("northwind.db")
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS Categories (
        CategoryID INTEGER PRIMARY KEY AUTOINCREMENT,
        CategoryName TEXT NOT NULL,
        Description TEXT
    )""")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Products (
        ProductID INTEGER PRIMARY KEY AUTOINCREMENT,
        ProductName TEXT NOT NULL,
        CategoryID INTEGER,
        UnitPrice REAL NOT NULL,
        UnitsInStock INTEGER NOT NULL,
        FOREIGN KEY (CategoryID) REFERENCES Categories(CategoryID)
    )""")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Customers (
        CustomerID TEXT PRIMARY KEY,
        CompanyName TEXT NOT NULL,
        ContactName TEXT,
        Phone TEXT
    )""")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Orders (
        OrderID INTEGER PRIMARY KEY AUTOINCREMENT,
        CustomerID TEXT,
        OrderDate TEXT NOT NULL,
        ShippedDate TEXT,
        ShipName TEXT, -- Plaka bilgisi burada tutulur
        FOREIGN KEY (CustomerID) REFERENCES Customers(CustomerID)
    )""")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS "Order Details" (
        OrderID INTEGER,
        ProductID INTEGER,
        UnitPrice REAL NOT NULL,
        Quantity INTEGER NOT NULL,
        PRIMARY KEY (OrderID, ProductID),
        FOREIGN KEY (OrderID) REFERENCES Orders(OrderID),
        FOREIGN KEY (ProductID) REFERENCES Products(ProductID)
    )""")

    # Eğer tablolar boşsa örnek otopark verilerini ekle
    cur.execute("SELECT COUNT(*) FROM Categories")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO Categories (CategoryName, Description) VALUES (?, ?)",
            [
                ("Otomobil", "Standart binek araç park alanı"),
                ("SUV / Jeep", "Geniş araç park alanı"),
                ("Motosiklet", "İki tekerlekli araç alanı"),
            ],
        )

        cur.executemany(
            "INSERT INTO Products (ProductName, CategoryID, UnitPrice, UnitsInStock) VALUES (?, ?, ?, ?)",
            [
                ("A-Blok (Standart)", 1, 50.0, 20),
                ("B-Blok (Geniş)", 2, 75.0, 10),
                ("M-Blok (Moto)", 3, 25.0, 15),
            ],
        )

        cur.executemany(
            "INSERT INTO Customers (CustomerID, CompanyName, ContactName, Phone) VALUES (?, ?, ?, ?)",
            [
                ("MISAF", "Misafir Sürücü", "Genel Kullanıcı", "0000 000 00 00"),
                ("ABONE1", "Bireysel Abone", "Ahmet Yılmaz", "0532 111 22 33"),
                ("ABONE2", "Kurumsal Abone", "Ayşe Demir", "0542 444 55 66"),
            ],
        )
        cur.execute(
            "INSERT INTO Orders (CustomerID, OrderDate, ShippedDate, ShipName) VALUES (?, ?, ?, ?)",
            ("ABONE1", "2026-12-30 09:30", None, "13 AA 101"),
        )
        o1 = cur.lastrowid
        cur.execute(
            'INSERT INTO "Order Details" (OrderID, ProductID, UnitPrice, Quantity) VALUES (?, ?, ?, ?)',
            (o1, 1, 50.0, 1),
        )
        cur.execute("UPDATE Products SET UnitsInStock = UnitsInStock - 1 WHERE ProductID = 1")

        cur.execute(
            "INSERT INTO Orders (CustomerID, OrderDate, ShippedDate, ShipName) VALUES (?, ?, ?, ?)",
            ("MISAF", "2026-12-30 10:15", None, "34 BJK 1903"),
        )
        o2 = cur.lastrowid
        cur.execute(
            'INSERT INTO "Order Details" (OrderID, ProductID, UnitPrice, Quantity) VALUES (?, ?, ?, ?)',
            (o2, 2, 75.0, 1),
        )
        cur.execute("UPDATE Products SET UnitsInStock = UnitsInStock - 1 WHERE ProductID = 2")
    conn.commit()
    conn.close()
if __name__ == "__main__":
    init_db()
    print("northwind.db başarıyla oluşturuldu!")