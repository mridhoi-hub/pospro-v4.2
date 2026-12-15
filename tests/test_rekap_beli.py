# Pengujian rumus finance (rekap/selisih/laba), rekap unik per tgl, dan pengeluaran Beli + role guard.
# Dijalankan lewat pytest.

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import format_tgl_wib
from app.services.finance import hitung_laba, hitung_ringkasan_rekap


def test_rumus_rekap_selisih_dan_laba() -> None:
    ringkasan = hitung_ringkasan_rekap(
        uang_fisik_laci=420_000,
        total_qris_livin=165_000,
        tunai_tercatat_app=400_000,
        qris_tercatat_app=150_000,
        cicilan_piutang_tunai=50_000,
        cicilan_hutang_tunai_laci=30_000,
        cicilan_piutang_qris=15_000,
    )
    # Kas diharapkan = 400.000 + 50.000 - 30.000 = 420.000
    assert ringkasan.kas_tunai_diharapkan == 420_000
    assert ringkasan.selisih_kas == 0
    # QRIS tercatat = 150.000 + 15.000 = 165.000 -> selisih 0
    assert ringkasan.selisih_qris == 0
    # Omset kotor = 420.000 + 165.000 = 585.000
    assert ringkasan.omset_kotor == 585_000

    laba = hitung_laba(omset=585_000, pengeluaran=200_000, modal_mati=300_000)
    assert laba.laba_operasi == 385_000
    assert laba.laba_bersih == 85_000


def test_rekap_unik_per_tanggal_tidak_ganda(client: TestClient) -> None:
    tgl_hari_ini = format_tgl_wib()

    # Catat penjualan tunai manual 100.000 & QRIS manual 50.000
    client.post(
        "/api/manual/jual",
        json={"items": [{"keterangan": "Item A", "angka_layar": "100"}], "metode": "tunai-manual", "bayar": 100_000},
        headers={"Authorization": "Bearer token-kasir"},
    )
    client.post(
        "/api/manual/jual",
        json={"items": [{"keterangan": "Item B", "angka_layar": "50"}], "metode": "qris-manual", "bayar": 50_000},
        headers={"Authorization": "Bearer token-kasir"},
    )

    # Simpan rekap pertama kali
    r1 = client.post(
        "/api/rekap",
        json={"tgl": tgl_hari_ini, "ket": "Shift 1", "uang_fisik_laci": 100_000, "total_qris_livin": 50_000},
        headers={"Authorization": "Bearer token-kasir"},
    )
    assert r1.status_code == 200
    assert r1.json()["diperbarui"] is False
    assert r1.json()["omset_kotor"] == 150_000

    # Simpan ulang tanggal yang sama -> memperbarui record yang ada, bukan menambah baru
    r2 = client.post(
        "/api/rekap",
        json={"tgl": tgl_hari_ini, "ket": "Tutup final", "uang_fisik_laci": 120_000, "total_qris_livin": 60_000},
        headers={"Authorization": "Bearer token-kasir"},
    )
    assert r2.status_code == 200
    assert r2.json()["diperbarui"] is True
    assert r2.json()["omset_kotor"] == 180_000

    daftar = client.get("/api/rekap", headers={"Authorization": "Bearer token-kasir"}).json()
    assert len(daftar) == 1
    assert daftar[0]["ket"] == "Tutup final"


def test_beli_multi_baris_dan_role_guard_edit_hapus(client: TestClient) -> None:
    res_beli = client.post(
        "/api/beli",
        json={
            "tgl": "2026-12-08",
            "items": [
                {"ket": "Mie Mentah", "kat": "Bahan Baku", "nominal": 75_000},
                {"ket": "Gas LPG", "kat": "Operasional", "nominal": 22_000},
            ],
        },
        headers={"Authorization": "Bearer token-kasir"},
    )
    assert res_beli.status_code == 201
    beli_id = res_beli.json()[0]["id"]

    # Kasir ditolak saat edit/hapus beli & rekap
    assert client.patch(
        f"/api/beli/{beli_id}",
        json={"nominal": 80_000},
        headers={"Authorization": "Bearer token-kasir"},
    ).status_code == 403
    assert client.delete(
        f"/api/beli/{beli_id}",
        headers={"Authorization": "Bearer token-kasir"},
    ).status_code == 403

    # Admin diizinkan edit beli
    res_edit = client.patch(
        f"/api/beli/{beli_id}",
        json={"nominal": 80_000},
        headers={"Authorization": "Bearer token-admin"},
    )
    assert res_edit.status_code == 200
    assert res_edit.json()["nominal"] == 80_000

    assert client.get("/beli").status_code == 200
    assert client.get("/tutup").status_code == 200


def test_riwayat_beli_menyertakan_total_dan_jumlah_per_tanggal(
    client: TestClient,
) -> None:
    headers = {"Authorization": "Bearer token-kasir"}
    for tgl, items in (
        (
            "2026-12-10",
            [
                {"ket": "Beras", "nominal": 50_000},
                {"ket": "Minyak", "nominal": 25_000},
            ],
        ),
        ("2026-12-09", [{"ket": "Gas", "nominal": 30_000}]),
    ):
        response = client.post(
            "/api/beli",
            json={"tgl": tgl, "items": items},
            headers=headers,
        )
        assert response.status_code == 201

    response = client.get("/api/beli", headers=headers)

    assert response.status_code == 200
    by_date: dict[str, list[dict[str, object]]] = {}
    for item in response.json():
        by_date.setdefault(item["tgl"], []).append(item)

    assert by_date["2026-12-10"][0]["total_harian"] == 75_000
    assert by_date["2026-12-10"][0]["jumlah_harian"] == 2
    assert by_date["2026-12-09"][0]["total_harian"] == 30_000
    assert by_date["2026-12-09"][0]["jumlah_harian"] == 1
