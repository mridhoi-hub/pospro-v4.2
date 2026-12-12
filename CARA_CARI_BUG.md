# Panduan Melacak & Memperbaiki Bug (CARA_CARI_BUG.md)

Semua error dan log di POSPro v4 mencantumkan nama file/fungsi asal (contoh: `[kasir_service.buat_transaksi_jual] ...` atau `[cart.js] ...`) sehingga mudah dilacak langsung dari Terminal Mac atau DevTools browser.

---

## 1. Langkah Cepat Membaca Error

1. **Lihat pesan Toast di layar HP/Mac** → Biasanya berasal langsung dari `detail` JSON API FastAPI.
2. **Buka Terminal Mac tempat `uvicorn` berjalan** → Cari baris berawalan `[nama_modul]`.
3. **Buka DevTools Browser** (`Cmd + Option + I` di Chrome Mac) → Tab **Console** dan tab **Network** (filter `Fetch/XHR`) untuk melihat status HTTP (`400`, `401`, `403`, `409`, `422`, `500`) dan payload responsnya.

---

## 2. Daftar Gejala Umum & Lokasi Pengecekan

| Gejala | Kemungkinan Penyebab | File untuk Dicek |
|---|---|---|
| **Login Admin gagal / ditolak `403`** | Akun Firebase Auth belum punya custom claim `role=admin` | Jalankan `scripts/migrate_legacy_firestore.py --apply --admin-email ...`, cek `services/auth_service.py` |
| **PIN Kasir terkunci** | Salah PIN 5× berturut-turut (terkunci 5 menit) | Tunggu 5 menit atau cek `pin_max_gagal` / `pin_kunci_detik` di `app/config.py` dan `auth_service.py` |
| **QRIS tidak muncul** | `QRIS_BASE` di `.env` kosong atau tidak valid | Isi `QRIS_BASE` di `.env`, cek `app/services/qris.py` |
| **Selisih Kas Tutup Kasir tidak cocok** | Ada cicilan piutang tunai atau bayar hutang dari laci hari itu | Cek `app/services/finance.py` (`hitung_ringkasan_rekap`) & `services/hutang_piutang_utils.py` (`hitung_agregasi_cicilan_harian`) |
| **Draft Tahan Pesanan error `409 Conflict`** | Draft sudah lebih dulu diklaim kasir lain secara atomik | Perilaku normal anti-dobel-klaim; cek `repositories/draft_repo.py` (`claim_draft_atomic`) |
| **Menu/Kasbon harga berbeda dengan tampilan** | Total selalu dihitung ulang di server dari `kp_menu` | Cek `services/kasir_service.py` (`validasi_dan_hitung_items`) |
| **Printer Bluetooth tidak terhubung** | Browser bukan Chrome/Edge atau tidak diakses via `localhost`/HTTPS | Cek `app/static/js/printer.js` dan pastikan printer thermal menyala |
| **HP di Wi-Fi tidak bisa akses API (`CORS`)** | IP lokal Mac belum masuk `CORS_ORIGINS` | Tambahkan `http://<IP-MAC>:8000` di `.env`, lalu restart `uvicorn` |

---

## 3. Menjalankan Tes Terarah Saat Mengubah Kode

```bash
# Tes spesifik modul yang baru disentuh
pytest -v tests/test_auth_pin.py
pytest -v tests/test_menu_kasir.py
pytest -v tests/test_qris_manual.py
pytest -v tests/test_rekap_beli.py
pytest -v tests/test_hutang_piutang.py
pytest -v tests/test_laporan.py
```

Seluruh rumus perhitungan uang hanya berada di `app/services/finance.py`—ubah satu tempat saja dan jalankan `pytest -v` untuk memverifikasi dampaknya ke Rekap, Hutang/Piutang, dan Laporan.
