# Pengujian Menu, Kasir (hitung total & kembalian di server), dan transaksi atomik Tahan Pesanan (kp_draft).
# Dijalankan lewat pytest.

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient


def _tambah_menu(client: TestClient, nama: str = "Mie Ayam", harga: int = 15000) -> dict:
    res = client.post(
        "/api/menu",
        json={"nama": nama, "harga": harga, "kat": "Makanan", "ikon": "🍜"},
        headers={"Authorization": "Bearer token-admin"},
    )
    assert res.status_code == 201
    return res.json()


def test_draft_tidak_bisa_diambil_dua_kali(client: TestClient) -> None:
    menu = _tambah_menu(client, "Bakso Urat", 18000)
    res_draft = client.post(
        "/api/draft",
        json={"label": "Meja 3", "items": [{"menu_id": menu["id"], "qty": 2, "notes": "Pedas"}]},
        headers={"Authorization": "Bearer token-kasir"},
    )
    assert res_draft.status_code == 201
    draft_id = res_draft.json()["id"]
    assert res_draft.json()["total"] == 36000

    # Simulasi 2 kasir memanggil draft yang sama bersamaan
    def _ambil(tok: str) -> int:
        r = client.post(
            f"/api/draft/{draft_id}/ambil",
            headers={"Authorization": f"Bearer {tok}"},
        )
        return r.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        hasil = list(pool.map(_ambil, ["token-kasir", "token-kasir-2"]))

    assert sorted(hasil) == [200, 409]
    assert client.get("/api/draft", headers={"Authorization": "Bearer token-kasir"}).json() == []


def test_jual_validasi_total_dan_kembalian_di_server(client: TestClient) -> None:
    menu = _tambah_menu(client, "Es Teh", 5000)

    # Bayar kurang dari total -> ditolak 400
    res_kurang = client.post(
        "/api/jual",
        json={"items": [{"menu_id": menu["id"], "qty": 3}], "metode": "tunai", "bayar": 10000},
        headers={"Authorization": "Bearer token-kasir"},
    )
    assert res_kurang.status_code == 400

    # Bayar tunai cukup -> subtotal, total, dan kembalian dihitung server
    res_tunai = client.post(
        "/api/jual",
        json={"items": [{"menu_id": menu["id"], "qty": 3, "notes": "Sedikit es"}], "metode": "tunai", "bayar": 20000},
        headers={"Authorization": "Bearer token-kasir"},
    )
    assert res_tunai.status_code == 201
    body = res_tunai.json()
    assert body["total"] == 15000
    assert body["kembalian"] == 5000
    assert body["items"][0]["subtotal"] == 15000

    # Bayar QRIS -> bayar otomatis diset sama dengan total dan kembalian 0
    res_qris = client.post(
        "/api/jual",
        json={"items": [{"menu_id": menu["id"], "qty": 2}], "metode": "qris", "bayar": 0},
        headers={"Authorization": "Bearer token-kasir"},
    )
    assert res_qris.status_code == 201
    qris_body = res_qris.json()
    assert qris_body["total"] == 10000
    assert qris_body["bayar"] == 10000
    assert qris_body["kembalian"] == 0


def test_role_menu_dan_halaman_menu_kasir(client: TestClient) -> None:
    # Kasir boleh baca menu, dilarang tambah menu
    assert client.get("/api/menu", headers={"Authorization": "Bearer token-kasir"}).status_code == 200
    res_post = client.post(
        "/api/menu",
        json={"nama": "Nasi Goreng", "harga": 15000, "kat": "Makanan"},
        headers={"Authorization": "Bearer token-kasir"},
    )
    assert res_post.status_code == 403

    assert client.get("/menu").status_code == 200
    assert client.get("/kasir").status_code == 200
