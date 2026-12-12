# Peta Fitur POSPro v4

Panduan cepat mencari lokasi file backend, frontend, dan pengujian untuk setiap fitur.

| Fitur | Halaman / Template | JavaScript (Client) | Router & Service (Backend) | Repository & Skema |
|---|---|---|---|---|
| **Login Admin & PIN Kasir** | `app/templates/login.html` | `auth.js`, `login_page.js` | `routers/auth.py`, `services/auth_service.py` | `users_repo.py`, `schemas/auth.py` |
| **Kelola Kasir (Admin)** | `app/templates/users.html` | `users.js` | `routers/users.py`, `services/users_service.py` | `users_repo.py`, `schemas/users.py` |
| **Katalog Menu (Polling 5s)** | `app/templates/menu.html` | `menu.js`, `cart_store.js` | `routers/menu.py`, `services/menu_service.py` | `menu_repo.py`, `schemas/menu.py` |
| **Keranjang, Draft Atomik, & Struk** | `app/templates/kasir.html` | `cart.js`, `struk.js`, `qris.js` | `routers/kasir.py`, `services/kasir_service.py` | `draft_repo.py`, `jual_repo.py`, `schemas/kasir.py` |
| **Kalkulator Manual (`*1000`) & QRIS** | `app/templates/manual.html` | `calculator.js`, `qris.js` | `routers/manual.py`, `services/manual_service.py`, `services/qris.py` | `jual_repo.py`, `schemas/manual.py`, `services/finance.py` |
| **Pengeluaran Multi-Baris** | `app/templates/beli.html` | `beli.js` | `routers/beli.py`, `services/beli_service.py` | `beli_repo.py`, `schemas/beli.py` |
| **Tutup Kasir (Rekap Unik/Tgl)** | `app/templates/tutup.html` | `tutup.js` | `routers/rekap.py`, `services/rekap_service.py`, `services/finance.py` | `rekap_repo.py`, `schemas/rekap.py` |
| **Hutang, Piutang, Kasbon, & Cicilan** | `app/templates/hutang.html` | `hutang.js`, `hutang_ui.js`, `hutang_struk.js` | `routers/hutang.py`, `routers/piutang.py`, `services/hutang_piutang.py`, `hutang_piutang_utils.py` | `hutang_repo.py`, `piutang_repo.py`, `schemas/hutang_piutang.py` |
| **Laporan, Laba Rugi, 5 Grafik, CSV** | `app/templates/laporan.html` | `report.js`, `charts.js`, `laporan_history.js` | `routers/laporan.py`, `services/laporan_service.py`, `laporan_utils.py` | `schemas/laporan.py`, `services/finance.py` |
| **Atur Profil, Struk, Menu, & Bluetooth** | `app/templates/atur.html` | `atur.js`, `atur_menu.js`, `printer.js` | `routers/atur.py`, `services/atur_service.py`, `routers/menu.py` | `app_repo.py`, `schemas/atur.py` |
| **Utilitas Bersama & Tata Letak** | `base.html`, `partials/*.html` | `api.js`, `utils.js`, `custom.css` | `app/main.py`, `app/config.py`, `routers/pages.py` | `base_repo.py`, `firestore_client.py` |

### Koleksi Cloud Firestore
- `kp_app`: pengaturan warung (`profil`, `kategori`). Dokumen `admin_cred` diblokir di `app_repo.py`.
- `kp_users`: profil kasir beserta `pin_hash` (`bcrypt`, tidak pernah dikirim ke browser).
- `kp_menu`: daftar menu & harga sumber kebenaran server.
- `kp_draft`: pesanan ditahan sementara (diambil atomik via transaksi Firestore).
- `kp_jual`: riwayat transaksi POS & kalkulator manual.
- `kp_beli`: pengeluaran harian (termasuk flag `is_hutang` & `hutang_id`).
- `kp_rekap`: tutup kasir unik per tanggal (`rekap_YYYY-MM-DD`).
- `kp_hutang` & `kp_piutang`: catatan hutang supplier, kasbon pelanggan, dan riwayat cicilan.
