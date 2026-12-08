"""Mengisi database KasirKu dengan data demo yang saling terhubung.
Jalankan setelah schema.sql dan init_db.py: python seed_data.py
Aman dijalankan ulang: data demo hanya dimasukkan satu kali.
"""
import os
import random
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

import psycopg2
from werkzeug.security import generate_password_hash

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:david@localhost:5432/kasir_db")
random.seed(20261208)
today = date.today()

categories_data = [
    "Makanan Ringan", "Minuman", "Susu & Dairy", "Makanan Instan", "Roti & Bakery",
    "Bahan Pokok", "Makanan Kaleng", "Bumbu & Saus", "Perawatan Diri", "Kebutuhan Rumah"
]
suppliers_data = [
    ("PT Sumber Pangan", "081200000101"), ("CV Segar Makmur", "081200000102"),
    ("UD Berkah Jaya", "081200000103"), ("PT Minuman Nusantara", "081200000104"),
    ("CV Roti Sejahtera", "081200000105"), ("PT Dairy Indonesia", "081200000106"),
    ("UD Sembako Sentosa", "081200000107"), ("PT Prima Distribusi", "081200000108"),
    ("CV Mitra Niaga", "081200000109"), ("PT Rumah Bersih", "081200000110")
]
products_data = [
    ("Keripik Kentang", "Makanan Ringan", 12000), ("Biskuit Cokelat", "Makanan Ringan", 9500),
    ("Wafer Keju", "Makanan Ringan", 8000), ("Air Mineral 600ml", "Minuman", 4000),
    ("Teh Melati 350ml", "Minuman", 5500), ("Jus Jeruk 250ml", "Minuman", 7000),
    ("Susu UHT Cokelat", "Susu & Dairy", 8500), ("Yogurt Stroberi", "Susu & Dairy", 11000),
    ("Keju Slice", "Susu & Dairy", 18000), ("Mi Goreng Instan", "Makanan Instan", 3500),
    ("Roti Tawar", "Roti & Bakery", 16000), ("Roti Cokelat", "Roti & Bakery", 9000),
    ("Beras 5kg", "Bahan Pokok", 72000), ("Gula Pasir 1kg", "Bahan Pokok", 17000),
    ("Sarden Kaleng", "Makanan Kaleng", 14500), ("Saus Tomat", "Bumbu & Saus", 10000),
    ("Kecap Manis", "Bumbu & Saus", 13000), ("Sabun Mandi", "Perawatan Diri", 5000),
    ("Pasta Gigi", "Perawatan Diri", 12500), ("Deterjen 800g", "Kebutuhan Rumah", 21000)
]

conn = psycopg2.connect(DATABASE_URL)
try:
    conn.autocommit = False
    with conn.cursor() as cur:
        cur.execute("""CREATE TABLE IF NOT EXISTS demo_seed_runs (
            seed_name VARCHAR(80) PRIMARY KEY, seeded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        cur.execute("SELECT 1 FROM demo_seed_runs WHERE seed_name=%s", ("kasirku_demo_v1",))
        if cur.fetchone():
            print("Data dummy sudah pernah dimasukkan. Tidak ada data yang ditambahkan ulang.")
            conn.rollback()
        else:
            # Akun admin tetap memakai password standar project; buat 10 akun kasir demo.
            cur.execute("""INSERT INTO users(username,password_hash,role,is_active)
                VALUES(%s,%s,'admin',TRUE) ON CONFLICT(username) DO NOTHING""",
                ("admin", generate_password_hash("admin123")))
            cashier_ids = []
            for i in range(1, 11):
                username = f"kasir{i}"
                cur.execute("""INSERT INTO users(username,password_hash,role,is_active)
                    VALUES(%s,%s,'cashier',TRUE)
                    ON CONFLICT(username) DO UPDATE SET password_hash=EXCLUDED.password_hash, role='cashier', is_active=TRUE
                    RETURNING id_user""", (username, generate_password_hash("kasir123")))
                cashier_ids.append(cur.fetchone()[0])
            cur.execute("SELECT id_user FROM users WHERE username='admin'")
            admin_id = cur.fetchone()[0]

            category_ids = {}
            for name in categories_data:
                cur.execute("INSERT INTO categories(category_name) VALUES(%s) ON CONFLICT(category_name) DO NOTHING", (name,))
                cur.execute("SELECT id_category FROM categories WHERE category_name=%s", (name,))
                category_ids[name] = cur.fetchone()[0]

            supplier_ids = []
            for name, phone in suppliers_data:
                cur.execute("INSERT INTO suppliers(supplier_name,phone) VALUES(%s,%s) RETURNING id_supplier", (name, phone))
                supplier_ids.append(cur.fetchone()[0])

            product_ids = []
            for name, category, price in products_data:
                cur.execute("""SELECT id_product FROM products WHERE product_name=%s AND id_category=%s ORDER BY id_product LIMIT 1""", (name, category_ids[category]))
                row = cur.fetchone()
                if row:
                    product_ids.append(row[0])
                else:
                    cur.execute("""INSERT INTO products(id_category,product_name,selling_price)
                        VALUES(%s,%s,%s) RETURNING id_product""", (category_ids[category], name, price))
                    product_ids.append(cur.fetchone()[0])

            # Dua belas aturan diskon untuk produk dengan tanggal kedaluwarsa dekat.
            for idx, product_id in enumerate(product_ids[:12]):
                cur.execute("""INSERT INTO discount_rules(id_product,min_days,max_days,discount_percent)
                    VALUES(%s,1,3,%s)""", (product_id, Decimal(20 + (idx % 3) * 5)))

            # Dua puluh pembelian dan batch. Dua batch kedaluwarsa untuk contoh stok expired.
            batch_ids = []
            batch_stocks = {}
            for i, product_id in enumerate(product_ids):
                supplier_id = supplier_ids[i % len(supplier_ids)]
                purchase_date = datetime.combine(today - timedelta(days=25 - i), datetime.min.time())
                cur.execute("""INSERT INTO purchases(id_supplier,id_user,purchase_date)
                    VALUES(%s,%s,%s) RETURNING id_purchase""", (supplier_id, admin_id, purchase_date))
                purchase_id = cur.fetchone()[0]
                initial = 70 + (i % 6) * 10
                if i in (18, 19):
                    expiry = today - timedelta(days=2 + (i - 18))
                    remaining = 0
                elif i < 8:
                    expiry = today + timedelta(days=2 + (i % 5))
                    remaining = initial
                else:
                    expiry = today + timedelta(days=35 + i)
                    remaining = initial
                cur.execute("""INSERT INTO product_batches(id_product,id_purchase,expiry_date,initial_stock,remaining_stock)
                    VALUES(%s,%s,%s,%s,%s) RETURNING id_batch""", (product_id, purchase_id, expiry, initial, remaining))
                batch_id = cur.fetchone()[0]
                batch_ids.append(batch_id)
                batch_stocks[batch_id] = {"remaining": remaining, "initial": initial, "expiry": expiry, "product": i}
                cur.execute("""INSERT INTO stock_movements(id_batch,movement_type,quantity,notes,movement_date)
                    VALUES(%s,'IN',%s,%s,%s)""", (batch_id, initial, "Stok masuk dari pembelian demo", purchase_date))
                if remaining == 0:
                    cur.execute("""INSERT INTO stock_movements(id_batch,movement_type,quantity,notes,movement_date)
                        VALUES(%s,'EXPIRED',%s,%s,%s)""", (batch_id, initial, "Batch demo sudah melewati tanggal kedaluwarsa", datetime.combine(expiry, datetime.min.time())))

            # 35 transaksi tersebar selama 10 hari, dengan 1-3 detail per transaksi.
            sale_count = 35
            for sale_no in range(sale_count):
                cashier_id = cashier_ids[sale_no % len(cashier_ids)]
                sale_day = today - timedelta(days=(sale_no % 10))
                sale_time = datetime.combine(sale_day, datetime.min.time()) + timedelta(hours=8 + (sale_no * 7) % 11, minutes=(sale_no * 13) % 60)
                candidate_batches = [b for b in batch_ids if batch_stocks[b]["remaining"] > 0 and batch_stocks[b]["expiry"] >= today]
                random.shuffle(candidate_batches)
                chosen = candidate_batches[:random.randint(1, 3)]
                detail_rows = []
                total = Decimal("0.00")
                for batch_id in chosen:
                    state = batch_stocks[batch_id]
                    qty = min(random.randint(1, 3), state["remaining"])
                    product_index = state["product"]
                    unit_price = Decimal(str(products_data[product_index][2]))
                    days_left = (state["expiry"] - today).days
                    discount_pct = Decimal("0")
                    if product_index < 12 and 1 <= days_left <= 3:
                        discount_pct = Decimal(str(20 + (product_index % 3) * 5))
                    gross = unit_price * qty
                    discount_amount = (gross * discount_pct / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                    total += gross - discount_amount
                    detail_rows.append((batch_id, qty, discount_amount))
                    state["remaining"] -= qty
                cur.execute("""INSERT INTO sales(id_user,sale_date,total)
                    VALUES(%s,%s,%s) RETURNING id_sale""", (cashier_id, sale_time, total))
                sale_id = cur.fetchone()[0]
                for batch_id, qty, discount_amount in detail_rows:
                    cur.execute("""INSERT INTO sale_details(id_sale,id_batch,quantity,discount)
                        VALUES(%s,%s,%s,%s)""", (sale_id, batch_id, qty, discount_amount))
                    cur.execute("""INSERT INTO stock_movements(id_batch,movement_type,quantity,notes,movement_date)
                        VALUES(%s,'OUT',%s,%s,%s)""", (batch_id, qty, f"Penjualan demo #{sale_id}", sale_time))

            # Simpan stok akhir setelah seluruh transaksi demo diproses.
            for batch_id, state in batch_stocks.items():
                cur.execute("UPDATE product_batches SET remaining_stock=%s WHERE id_batch=%s", (state["remaining"], batch_id))

            # Beberapa penyesuaian stok agar riwayat pergerakan lebih beragam.
            for batch_id in batch_ids[:10]:
                cur.execute("""INSERT INTO stock_movements(id_batch,movement_type,quantity,notes)
                    VALUES(%s,'ADJUSTMENT',1,'Penyesuaian stok demo')""", (batch_id,))

            cur.execute("INSERT INTO demo_seed_runs(seed_name) VALUES(%s)", ("kasirku_demo_v1",))
            conn.commit()
            print("Berhasil menambahkan data dummy ke seluruh tabel.")
            print("Akun admin: admin / admin123")
            print("Akun kasir: kasir1 sampai kasir10 / kasir123")
finally:
    conn.close()
