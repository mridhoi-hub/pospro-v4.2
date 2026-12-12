# POSPro v4 — Sistem Kasir Warung (Python 3.12 + FastAPI + Firestore)

Aplikasi kasir mobile-first untuk warung (`09.00–21.00 WIB`, zona waktu `Asia/Jakarta`). Seluruh transaksi, perhitungan total, kembalian, QRIS dinamis, hutang/piutang, rekap tutup kasir, dan laporan dikendalikan dari backend FastAPI dengan autentikasi Firebase Auth + PIN kasir `bcrypt`.

---

## 1. Menjalankan di Terminal Mac

```bash
# 1. Buat & aktifkan virtual environment Python 3.12
python3.12 -m venv venv
source venv/bin/activate

# 2. Pasang seluruh dependensi
pip install -r requirements.txt

# 3. Salin konfigurasi environment lalu isi kredensial Firebase & QRIS_BASE
cp .env.example .env

# 4. Jalankan seluruh unit & integration test (tanpa butuh internet)
pytest -v

# 5. Jalankan server development (bisa diakses Mac & HP satu Wi-Fi)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Atau menggunakan Docker:
```bash
docker build -t pospro-v4 .
docker run -p 8000:8000 --env-file .env pospro-v4
```

---

## 2. Membuka dari HP di Jaringan Wi-Fi yang Sama

1. Pastikan Mac dan HP berada di **Wi-Fi yang sama**.
2. Cek IP lokal Mac di Terminal:
   ```bash
   ipconfig getifaddr en0
   ```
   Misal hasilnya `192.168.1.15`.
3. Tambahkan `http://192.168.1.15:8000` ke `CORS_ORIGINS` di file `.env` (dipisah koma).
4. Jalankan server dengan `--host 0.0.0.0 --port 8000`.
5. Buka `http://192.168.1.15:8000` dari browser HP (Chrome Android disarankan jika memakai printer Bluetooth).
   *Catatan WebBluetooth:* Chrome hanya mengizinkan `navigator.bluetooth` lewat `localhost` atau HTTPS. Untuk cetak Bluetooth dari HP jarak jauh, gunakan reverse-proxy HTTPS (misalnya Caddy/Tailscale/Cloud Run) atau pasang server di cloud.

---

## 3. Penjelasan Asumsi Uang Laci, Hutang/Piutang, & Omset

Semua rumus uang terpusat di `app/services/finance.py`:

- **Omset Kotor Rekap:** `uang_fisik_laci + total_qris_livin`.
  Pada jam sibuk, transaksi yang belum sempat diketik ke kasir otomatis tercakup saat hitung fisik uang laci & total mutasi QRIS Livin waktu tutup toko.
- **Kas Tunai Diharapkan:**
  `tunai_tercatat_app + cicilan_piutang_tunai_hari_itu - cicilan_hutang_tunai_laci_hari_itu`
  - **Mengapa pembayaran hutang dari laci mengurangi kas diharapkan, bukan omset?** Karena uang omset penjualan hari ini memang benar masuk, hanya saja sebagian uang tunai di laci dipakai membayar hutang ke supplier (`metode = tunai_laci`). Jika dibayar via `transfer` atau `qris` rekening bank, kas laci tidak berkurang.
  - **Cicilan Piutang (Kasbon):** Cicilan tunai masuk ke `kas_tunai_diharapkan`, sedangkan cicilan QRIS masuk ke `qris_tercatat_app` agar cocok dengan saldo QRIS Livin.
- **Selisih Kas & QRIS:** `uang_fisik_laci - kas_tunai_diharapkan` dan `total_qris_livin - qris_tercatat_app`.
- **Laba Operasi & Laba Bersih:** `laba_operasi = omset - pengeluaran`, `laba_bersih = laba_operasi - modal_mati`.

---

## 4. Migrasi Data Firestore Lama & Akun Admin

1. Deploy `firestore.rules` ke Firebase Console / CLI (`firebase deploy --only firestore:rules`) agar akses langsung browser ditolak (`allow read, write: if false;`).
2. Jalankan dry-run skrip migrasi terlebih dahulu:
   ```bash
   python3 scripts/migrate_legacy_firestore.py --admin-email admin@warung.id
   ```
3. Jika hasil dry-run sudah sesuai, jalankan dengan `--apply`:
   ```bash
   python3 scripts/migrate_legacy_firestore.py --apply --admin-email admin@warung.id
   ```
   Skrip ini akan:
   - Meng-hash PIN plaintext lama di `kp_users` menjadi `pin_hash` (`bcrypt`) dan menghapus field `pin`.
   - Mengisi field `tgl` (`YYYY-MM-DD` WIB) pada dokumen `kp_jual` lama.
   - Menghapus dokumen berbahaya `kp_app/admin_cred` jika masih ada.
   - Menetapkan custom claim `role="admin"` pada akun Firebase Auth admin.
