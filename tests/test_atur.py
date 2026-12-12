# Pengujian modul Pengaturan (Atur): profil warung, modal mati, layout struk, & role guard admin.
# Dijalankan via pytest tests/test_atur.py.

from __future__ import annotations

from fastapi.testclient import TestClient

ADMIN_H = {"Authorization": "Bearer token-admin"}
KASIR_H = {"Authorization": "Bearer token-kasir"}


def test_atur_profil_khusus_admin(client: TestClient) -> None:
    assert client.get("/api/atur/profil").status_code == 401
    assert client.get("/api/atur/profil", headers=KASIR_H).status_code == 403
    assert client.put("/api/atur/profil", headers=KASIR_H, json={"nama": "Hack"}).status_code == 403

    res = client.get("/api/atur/profil", headers=ADMIN_H)
    assert res.status_code == 200
    assert res.json()["print_lebar"] == "58"


def test_simpan_profil_terpropagasi_ke_struk_dan_laporan(client: TestClient) -> None:
    upd = client.put(
        "/api/atur/profil",
        headers=ADMIN_H,
        json={
            "nama": "Warung Mbak Sri",
            "alamat": "Jl. Kenanga 10",
            "ucapan": "Matur nuwun!",
            "modal": 250000,
            "logo": "★ MBK SRI ★",
            "subheader": "WA 08123456",
            "footer": "Buka 09.00-21.00 WIB",
            "print_lebar": "80",
            "print_font": "large",
            "print_waktu": False,
            "print_metode": True,
            "print_notes": False,
            "print_kasir": False,
            "print_autocut": False,
            "print_feed": 5,
            "print_ble_mode": "fast",
        },
    )
    assert upd.status_code == 200
    assert upd.json()["print_lebar"] == "80"
    assert upd.json()["print_feed"] == 5
    assert upd.json()["print_ble_mode"] == "fast"

    struk = client.get("/api/profil-struk", headers=KASIR_H)
    assert struk.status_code == 200
    assert struk.json()["logo"] == "★ MBK SRI ★"
    assert struk.json()["print_lebar"] == "80"
    assert struk.json()["print_waktu"] is False
    assert struk.json()["print_kasir"] is False
    assert struk.json()["print_autocut"] is False
    assert struk.json()["print_feed"] == 5
    assert struk.json()["print_ble_mode"] == "fast"

    lap = client.get("/api/laporan?periode=hari", headers=KASIR_H)
    assert lap.status_code == 200
    assert lap.json()["ringkasan"]["modal_mati"] == 250000
    assert lap.json()["ringkasan"]["laba_bersih"] == -250000


def test_validasi_opsi_print_dan_kelola_menu_admin(client: TestClient) -> None:
    bad = client.put(
        "/api/atur/profil",
        headers=ADMIN_H,
        json={"nama": "Warung", "print_lebar": "120", "print_font": "medium"},
    )
    assert bad.status_code == 422

    kat = client.post("/api/kategori", headers=ADMIN_H, json={"nama": "Camilan"})
    assert kat.status_code == 201
    assert "Camilan" in kat.json()

    menu = client.post(
        "/api/menu",
        headers=ADMIN_H,
        json={"ikon": "🍟", "nama": "Kentang", "harga": 10000, "kat": "Camilan"},
    )
    assert menu.status_code == 201
    mid = menu.json()["id"]

    off = client.patch(f"/api/menu/{mid}", headers=ADMIN_H, json={"aktif": False})
    assert off.status_code == 200
    assert off.json()["aktif"] is False
