# KasirKu — Web Kasir dengan Diskon Barang Mendekati Expired

Aplikasi final project Database menggunakan **Python Flask + PostgreSQL** dengan antarmuka dashboard terpisah untuk Admin dan Kasir.

## Fitur dan pemisahan role

### Admin
- Dashboard admin dengan sidebar khusus.
- Kartu ringkasan omzet, transaksi, jumlah produk, stok, batch mendekati expired, dan akun kasir aktif.
- Grafik pendapatan 7 hari terakhir dan grafik 5 produk terlaris selama 30 hari.
- CRUD produk, kategori, supplier, aturan diskon, dan akun pengguna.
- Mencatat pembelian dan batch produk beserta tanggal kedaluwarsa.
- Melihat stok, semua transaksi, dan laporan ringkas.

### Kasir
- Dashboard kasir terpisah dengan sidebar yang lebih sederhana.
- Grafik pendapatan pribadi 7 hari terakhir.
- Ringkasan transaksi dan omzet milik akun kasir tersebut.
- Menu transaksi/POS untuk mencari dan memilih produk berdasarkan batch.
- Riwayat transaksi yang hanya menampilkan transaksi milik kasir yang sedang login.

### Sistem persediaan dan penjualan
- Diskon otomatis saat checkout berdasarkan jumlah hari menuju expired.
- Batch dengan tanggal expired terdekat ditampilkan lebih dahulu (FEFO).
- Stok batch berkurang setelah transaksi berhasil.
- Stok batch yang sudah kedaluwarsa otomatis diubah menjadi 0 dan dicatat sebagai `EXPIRED`.
- Hak akses diperiksa di sisi server; kasir tidak dapat membuka URL admin secara langsung.

## Persiapan
1. Install Python 3.10+ dan PostgreSQL.
2. Buat database:
   ```sql
   CREATE DATABASE kasir_db;
   ```
3. Buka terminal pada folder project, lalu install:
   ```bash
   pip install -r requirements.txt
   ```
4. Jalankan skema database:
   ```bash
   psql -U postgres -d kasir_db -f schema.sql
   ```
   Alternatif: buka `schema.sql` di pgAdmin Query Tool setelah memilih database `kasir_db`, lalu jalankan.
5. Buat atau siapkan akun admin:
   ```bash
   python init_db.py
   ```
   Script ini membuat admin `admin / admin123`. Jika username `admin` sudah ada, password akun tersebut akan diatur ulang menjadi `admin123`.
6. Jalankan aplikasi:
   ```bash
   python app.py
   ```
7. Buka `http://127.0.0.1:5000`.

Default koneksi database:
`postgresql://postgres:postgres@localhost:5432/kasir_db`

Jika username/password PostgreSQL berbeda, ubah `DATABASE_URL` pada environment sebelum menjalankan script. Contoh PowerShell:
```powershell
$env:DATABASE_URL="postgresql://postgres:password_kamu@localhost:5432/kasir_db"
python init_db.py
python app.py
```
Gunakan password PostgreSQL milik sendiri; jangan kirim password tersebut ke orang lain.

## Membuat akun kasir
1. Login sebagai admin (`admin / admin123` pada database baru).
2. Buka menu **Pengguna** pada sidebar.
3. Isi username dan password baru, lalu pilih role **Kasir**.
4. Klik **Buat pengguna**.
5. Logout, kemudian login menggunakan akun kasir yang baru dibuat. Sistem otomatis mengarahkan akun kasir ke dashboard kasir.

## Alur penggunaan
1. Login sebagai admin.
2. Tambahkan kategori, produk, supplier, dan aturan diskon.
3. Catat pembelian di menu Pembelian. Satu pembelian membuat satu batch produk.
4. Buka menu Stok & Expired untuk melihat jumlah dan status kedaluwarsa.
5. Buat akun kasir melalui menu Pengguna.
6. Login sebagai kasir dan lakukan penjualan melalui menu Transaksi / POS.
7. Sistem mengurangi stok setelah transaksi berhasil.

## Aturan diskon
Admin menentukan rentang `min_days` sampai `max_days` dan persentase diskon untuk produk. Contoh:
- 1–3 hari: diskon 20%
- 4–7 hari: diskon 10%

Aturan diskon diterapkan otomatis jika sisa hari menuju expired berada dalam rentang tersebut. Jika beberapa aturan cocok, sistem memakai persentase diskon terbesar.

## Pengurangan stok expired
Tanggal kedaluwarsa dibandingkan dengan `CURRENT_DATE` PostgreSQL. Ketika aplikasi menerima request, sistem memeriksa batch yang tanggal expired-nya sudah lewat, mengubah `remaining_stock` menjadi 0, dan mencatat pergerakannya sebagai `EXPIRED`.
Untuk pemeriksaan terjadwal saat aplikasi tidak dibuka, perintah berikut dapat dijalankan melalui Task Scheduler/cron:
```bash
flask --app app expire-stock
```

## Catatan
- Grafik menggunakan Chart.js dari CDN, sehingga koneksi internet diperlukan agar grafik dimuat.
- Ini starter project akademik. Sebelum digunakan secara nyata, tambahkan CSRF protection, validasi form lebih ketat, audit log, pengaturan password, dan konfigurasi deployment.
