# Pengujian modul Laporan: agregasi omset tanpa dobel hitung, Laba Rugi, ranking menu, & CSV.
# Dijalankan via pytest tests/test_laporan.py.

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import format_tgl_wib
from app.repositories.app_repo import AppRepo
from app.repositories.jual_repo import JualRepo
from tests.conftest import FakeFirestore

ADMIN_H = {"Authorization": "Bearer token-admin"}
KASIR_H = {"Authorization": "Bearer token-kasir"}


def test_laporan_laba_rugi_tanpa_dobel_hitung_saat_rekap_ada(
    client: TestClient, fake_db: FakeFirestore
) -> None:
    tgl = format_tgl_wib()
    AppRepo(db=fake_db).save_setting("profil", {"nama": "Warung Uji", "modal": 100000})

    m1 = client.post(
        "/api/menu",
        headers=ADMIN_H,
        json={"ikon": "🍜", "nama": "Mie Ayam", "harga": 15000, "kat": "Makanan"},
    ).json()["id"]
    m2 = client.post(
        "/api/menu",
        headers=ADMIN_H,
        json={"ikon": "🧋", "nama": "Es Teh", "harga": 5000, "kat": "Minuman"},
    ).json()["id"]

    # 2x Mie Ayam tunai = 30.000, 1x Es Teh qris = 5.000
    j1 = client.post(
        "/api/jual",
        headers=KASIR_H,
        json={"items": [{"menu_id": m1, "qty": 2}], "metode": "tunai", "bayar": 50000},
    )
    assert j1.status_code == 201
    j2 = client.post(
        "/api/jual",
        headers=KASIR_H,
        json={"items": [{"menu_id": m2, "qty": 1}], "metode": "qris", "bayar": 5000},
    )
    assert j2.status_code == 201

    client.post(
        "/api/beli",
        headers=KASIR_H,
        json={"tgl": tgl, "items": [{"ket": "Ayam", "kat": "Bahan Baku", "nominal": 20000}]},
    )

    # Sebelum rekap: omset = 30.000 + 5.000 = 35.000
    lap1 = client.get("/api/laporan?periode=hari", headers=KASIR_H).json()
    assert lap1["ringkasan"]["omset_kotor"] == 35000
    assert lap1["ringkasan"]["laba_operasi"] == 15000
    assert lap1["ringkasan"]["laba_bersih"] == -85000
    assert lap1["menu_terlaris"][0]["nama"] == "Mie Ayam"
    assert lap1["menu_terlaris"][0]["qty"] == 2

    # Setelah tutup kasir: laci = 45.000 (ada +15.000 jam sibuk), Livin = 10.000 -> omset = 55.000 (tidak dobel!)
    client.post(
        "/api/rekap",
        headers=KASIR_H,
        json={"tgl": tgl, "uang_fisik_laci": 45000, "total_qris_livin": 10000},
    )
    lap2 = client.get("/api/laporan?periode=hari", headers=KASIR_H).json()
    assert lap2["ringkasan"]["total_cash"] == 45000
    assert lap2["ringkasan"]["total_qris"] == 10000
    assert lap2["ringkasan"]["omset_kotor"] == 55000
    assert lap2["ringkasan"]["penyesuaian_cash_rekap"] == 15000
    assert lap2["ringkasan"]["laba_operasi"] == 35000
    assert lap2["ringkasan"]["laba_bersih"] == -65000
    assert lap2["rekaps"][0]["uang_fisik_laci"] == 45000
    assert lap2["rekaps"][0]["total_qris_livin"] == 10000
    assert lap2["rekaps"][0]["omset_kotor"] == 55000


def test_laporan_jam_sibuk_data_lama_dan_ringkasan_hp(
    client: TestClient, fake_db: FakeFirestore
) -> None:
    JualRepo(db=fake_db).create_jual(
        {
            "waktu": "10/12/2026, 13:25:00",
            "itemLabel": "Bakso×1",
            "items": [{"menu_id": "x", "ikon": "🍲", "nama": "Bakso", "harga": 18000, "qty": 1, "subtotal": 18000}],
            "total": 18000,
            "bayar": 20000,
            "kembalian": 2000,
            "metode": "tunai",
            "ts": 1765347900,
        }
    )
    client.post(
        "/api/piutang",
        headers=KASIR_H,
        json={"nama_pihak": "Pak Andi", "nominal_awal": 22000},
    )

    lap = client.get(
        "/api/laporan?periode=custom&dari=2026-12-10&sampai=2026-12-10",
        headers=KASIR_H,
    )
    assert lap.status_code == 200
    data = lap.json()
    assert data["jam_sibuk_omset"][13] == 18000
    assert data["ringkasan_hp"]["piutang_berjalan_total"] == 22000


def test_edit_hapus_jual_khusus_admin_dan_export_csv(client: TestClient) -> None:
    m_id = client.post(
        "/api/menu",
        headers=ADMIN_H,
        json={"ikon": "☕", "nama": "Kopi Hitam", "harga": 8000, "kat": "Minuman"},
    ).json()["id"]
    jid = client.post(
        "/api/jual",
        headers=KASIR_H,
        json={"items": [{"menu_id": m_id, "qty": 1}], "metode": "tunai", "bayar": 10000},
    ).json()["id"]

    assert client.patch(f"/api/jual/{jid}", headers=KASIR_H, json={"total": 9000}).status_code == 403
    assert client.delete(f"/api/jual/{jid}", headers=KASIR_H).status_code == 403

    upd = client.patch(f"/api/jual/{jid}", headers=ADMIN_H, json={"total": 9000, "bayar": 10000})
    assert upd.status_code == 200
    assert upd.json()["kembalian"] == 1000

    csv_j = client.get("/api/laporan/export?jenis=jual&periode=hari", headers=KASIR_H)
    assert csv_j.status_code == 200
    assert "Kopi Hitam" in csv_j.text

    assert client.delete(f"/api/jual/{jid}", headers=ADMIN_H).status_code == 200
