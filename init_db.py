import os
import psycopg2
from werkzeug.security import generate_password_hash

url = os.getenv("DATABASE_URL", "postgresql://postgres:david@localhost:5432/kasir_db")
conn = psycopg2.connect(url)
try:
    with conn.cursor() as cur:
        cur.execute("""
        INSERT INTO users(username,password_hash,role)
        VALUES(%s,%s,'admin')
        ON CONFLICT(username) DO UPDATE SET password_hash=EXCLUDED.password_hash, role='admin', is_active=TRUE
        """, ("admin", generate_password_hash("admin123")))
    conn.commit()
finally:
    conn.close()
print("Akun admin siap: username=admin, password=admin123")
