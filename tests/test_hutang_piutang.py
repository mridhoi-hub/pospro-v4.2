# Pengujian modul Hutang & Piutang: cicilan, sisa/status, terlambat, kasbon kasir, beli hutang, & rekap.
# Dijalankan via pytest tests/test_hutang_piutang.py.

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import format_tgl_wib
from app.services.finance import hitung_sisa_dan_status_hutang_piutang

ADMIN_H = {"Authorization": "Bearer token-admin"}
KASIR_H = {"Authorization": "Bearer token-kasir"}


def test_rumus_sisa_status_dan_terlambat() -> None:
    bayar1, sisa1, st1 = hitung_sisa_dan_status_hutang_piutang(
        nominal_awal=50000,
        pembayaran=[],
        jatuh_tempo="2026-12-20",
        tgl_hari_ini_wib="2026-12-10",
    )
    assert (bayar1, sisa1, st1) == (0, 50000, "belum_lunas")

    bayar2, sisa2, st2 = hitung_sisa_dan_status_hutang_piutang(
        nominal_awal=50000,
        pembayaran=[{"nominal": 20000}],
        jatuh_tempo="2026-12-20",
        tgl_hari_ini_wib="2026-12-10",
    )
    assert (bayar2, sisa2, st2) == (20000, 30000, "sebagian")

    _, sisa3, st3 = hitung_sisa_dan_status_hutang_piutang(
        nominal_awal=50000,
        pembayaran=[{"nominal": 20000}],
        jatuh_tempo="2026-12-09",
        tgl_hari_ini_wib="2026-12-10",
    )
    assert (sisa3, st3) == (30000, "terlambat")

    _, sisa4, st4 = hitung_sisa_dan_status_hutang_piutang(
        nominal_awal=50000,
        pembayaran=[{"nominal": 20000}, {"nominal": 30000}],
        jatuh_tempo="2026-12-09",
        tgl_hari_ini_wib="2026-12-10",
    )
    assert (sisa4, st4) == (0, "lunas")


def test_siklus_cicilan_dan_tolak_lebih_bayar(client: TestClient) -> None:
    buat = client.post(
        "/api/piutang",
        headers=KASIR_H,
        json={
            "nama_pihak": "Pak Slamet",
            "nominal_awal": 40000,
            "jatuh_tempo": "2099-01-01",
            "keterangan": "Kopi & Gorengan",
        },
    )
    assert buat.status_code == 201
    pid = buat.json()["id"]
    assert buat.json()["status"] == "belum_lunas"

    tolak = client.post(
        f"/api/piutang/{pid}/cicilan",
        headers=KASIR_H,
        json={"nominal": 45000, "metode": "tunai"},
    )
    assert tolak.status_code == 400

    cicil1 = client.post(
        f"/api/piutang/{pid}/cicilan",
        headers=KASIR_H,
        json={"nominal": 15000, "metode": "tunai"},
    )
    assert cicil1.status_code == 200
    assert cicil1.json()["sisa"] == 25000
    assert cicil1.json()["status"] == "sebagian"

    cicil2 = client.post(
        f"/api/piutang/{pid}/cicilan",
        headers=KASIR_H,
        json={"nominal": 25000, "metode": "qris"},
    )
    assert cicil2.status_code == 200
    assert cicil2.json()["sisa"] == 0
    assert cicil2.json()["status"] == "lunas"

    ring = client.get("/api/hutang/ringkasan", headers=KASIR_H).json()
    assert ring["piutang_berjalan_total"] == 0


def test_beli_hutang_otomatis_buat_hutang_dan_hapus_tag_saat_lunas(client: TestClient) -> None:
    tgl = format_tgl_wib()
    res_beli = client.post(
        "/api/beli",
        headers=KASIR_H,
        json={
            "tgl": tgl,
            "items": [
                {
                    "ket": "Beras 25kg",
                    "kat": "Bahan Baku",
                    "nominal": 300000,
                    "is_hutang": True,
                    "nama_pihak": "Toko Beras Jaya",
                    "jatuh_tempo": "2099-01-15",
                }
            ],
        },
    )
    assert res_beli.status_code == 201
    beli_item = res_beli.json()[0]
    assert beli_item["is_hutang"] is True
    hutang_id = beli_item["hutang_id"]
    assert hutang_id

    daftar_hutang = client.get("/api/hutang?status=berjalan", headers=KASIR_H).json()
    assert len(daftar_hutang) == 1
    assert daftar_hutang[0]["beli_id"] == beli_item["id"]

    lunas = client.post(
        f"/api/hutang/{hutang_id}/cicilan",
        headers=KASIR_H,
        json={"nominal": 300000, "metode": "tunai_laci", "tanggal": tgl},
    )
    assert lunas.status_code == 200
    assert lunas.json()["status"] == "lunas"

    daftar_beli = client.get("/api/beli", headers=KASIR_H).json()
    assert daftar_beli[0]["is_hutang"] is False


def test_kasbon_kasir_dan_integrasi_rekap_laci(client: TestClient) -> None:
    tgl = format_tgl_wib()
    menu_res = client.post(
        "/api/menu",
        headers=ADMIN_H,
        json={"ikon": "🍚", "nama": "Nasi Uduk", "harga": 12000, "kat": "Makanan"},
    )
    menu_id = menu_res.json()["id"]

    kasbon = client.post(
        "/api/piutang/kasbon",
        headers=KASIR_H,
        json={
            "nama_pihak": "Bu Rina",
            "items": [{"menu_id": menu_id, "qty": 2, "notes": "pedas"}],
            "jatuh_tempo": "2020-01-01",
        },
    )
    assert kasbon.status_code == 201
    piutang_id = kasbon.json()["id"]
    assert kasbon.json()["nominal_awal"] == 24000
    assert kasbon.json()["status"] == "terlambat"

    jual_tunai = client.post(
        "/api/jual",
        headers=KASIR_H,
        json={"items": [{"menu_id": menu_id, "qty": 1}], "metode": "tunai", "bayar": 20000},
    )
    assert jual_tunai.status_code == 201

    assert client.post(
        f"/api/piutang/{piutang_id}/cicilan",
        headers=KASIR_H,
        json={"nominal": 10000, "metode": "tunai", "tanggal": tgl},
    ).status_code == 200
    assert client.post(
        f"/api/piutang/{piutang_id}/cicilan",
        headers=KASIR_H,
        json={"nominal": 14000, "metode": "qris", "tanggal": tgl},
    ).status_code == 200

    hut = client.post(
        "/api/hutang",
        headers=KASIR_H,
        json={"nama_pihak": "Supplier Es", "nominal_awal": 30000, "tanggal": tgl},
    )
    hid = hut.json()["id"]
    assert client.post(
        f"/api/hutang/{hid}/cicilan",
        headers=KASIR_H,
        json={"nominal": 5000, "metode": "tunai_laci", "tanggal": tgl},
    ).status_code == 200
    assert client.post(
        f"/api/hutang/{hid}/cicilan",
        headers=KASIR_H,
        json={"nominal": 10000, "metode": "transfer", "tanggal": tgl},
    ).status_code == 200

    # Tunai jual 12.000 + cicilan piutang tunai 10.000 - bayar hutang tunai laci 5.000 = 17.000
    # QRIS jual 0 + cicilan piutang QRIS 14.000 = 14.000
    prev = client.get(
        f"/api/rekap/preview?tgl={tgl}&uang_fisik_laci=17000&total_qris_livin=14000",
        headers=KASIR_H,
    )
    assert prev.status_code == 200
    data = prev.json()
    assert data["tunai_tercatat_app"] == 12000
    assert data["cicilan_piutang_tunai"] == 10000
    assert data["cicilan_hutang_tunai_laci"] == 5000
    assert data["kas_tunai_diharapkan"] == 17000
    assert data["selisih_kas"] == 0
    assert data["qris_tercatat_app"] == 14000
    assert data["selisih_qris"] == 0


def test_role_guard_dan_export_csv_hutang_piutang(client: TestClient) -> None:
    hid = client.post(
        "/api/hutang",
        headers=KASIR_H,
        json={"nama_pihak": "Supplier A", "nominal_awal": 20000},
    ).json()["id"]
    pid = client.post(
        "/api/piutang",
        headers=KASIR_H,
        json={"nama_pihak": "Pelanggan B", "nominal_awal": 15000},
    ).json()["id"]

    assert client.patch(f"/api/hutang/{hid}", headers=KASIR_H, json={"nominal_awal": 25000}).status_code == 403
    assert client.delete(f"/api/hutang/{hid}", headers=KASIR_H).status_code == 403
    assert client.patch(f"/api/piutang/{pid}", headers=KASIR_H, json={"nominal_awal": 18000}).status_code == 403
    assert client.delete(f"/api/piutang/{pid}", headers=KASIR_H).status_code == 403

    assert client.patch(f"/api/hutang/{hid}", headers=ADMIN_H, json={"nominal_awal": 25000}).status_code == 200
    csv_h = client.get("/api/hutang/export", headers=KASIR_H)
    assert csv_h.status_code == 200
    assert "Supplier A" in csv_h.text
    csv_p = client.get("/api/piutang/export", headers=KASIR_H)
    assert csv_p.status_code == 200
    assert "Pelanggan B" in csv_p.text
