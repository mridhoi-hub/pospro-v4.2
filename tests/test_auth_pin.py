# Pengujian login PIN kasir (bcrypt, custom token, anti-bocoran hash, dan lockout 5x/5 menit).
# Dijalankan lewat pytest.

from __future__ import annotations

from fastapi.testclient import TestClient

from app.services.auth_service import AuthService
from app.services.users_service import hash_pin
from tests.conftest import FakeClock, FakeFirestore


def _buat_kasir(client: TestClient, nama: str = "Budi", pin: str = "2468") -> dict:
    res = client.post(
        "/api/users",
        json={"nama": nama, "pin": pin, "aktif": True},
        headers={"Authorization": "Bearer token-admin"},
    )
    assert res.status_code == 201
    return res.json()


def test_login_pin_sukses_dan_tidak_bocor_hash(client: TestClient, fake_db: FakeFirestore) -> None:
    kasir = _buat_kasir(client, "Sari", "1357")
    assert "pin_hash" not in kasir
    assert "pin" not in kasir

    # Pastikan di Firestore tersimpan pin_hash bcrypt, bukan PIN mentah
    doc_mentah = fake_db.collection("kp_users").document(kasir["id"]).get().to_dict()
    assert doc_mentah is not None
    assert doc_mentah["pin_hash"].startswith("$2")
    assert doc_mentah["pin_hash"] != "1357"

    res_login = client.post("/auth/pin", json={"user_id": kasir["id"], "pin": "1357"})
    assert res_login.status_code == 200
    body = res_login.json()
    assert body["custom_token"].startswith(f"custom:kasir:{kasir['id']}:kasir")
    assert "pin_hash" not in body["user"]


def test_lockout_pin_5x_salah_kunci_5_menit(client: TestClient, fake_clock: FakeClock) -> None:
    kasir = _buat_kasir(client, "Andi", "9999")
    user_id = kasir["id"]

    # Percobaan salah ke-1 s.d. ke-4 mengembalikan 401
    for ke in range(1, 5):
        res = client.post("/auth/pin", json={"user_id": user_id, "pin": "0000"})
        assert res.status_code == 401, f"Percobaan ke-{ke} harus 401"

    # Percobaan salah ke-5 memicu kunci 5 menit (HTTP 423)
    res_ke5 = client.post("/auth/pin", json={"user_id": user_id, "pin": "0000"})
    assert res_ke5.status_code == 423

    # Saat terkunci, bahkan PIN yang benar tetap ditolak 423
    res_benar_saat_kunci = client.post("/auth/pin", json={"user_id": user_id, "pin": "9999"})
    assert res_benar_saat_kunci.status_code == 423

    # Setelah lewat 5 menit (301 detik), PIN benar kembali berhasil
    fake_clock.now_ts += 301
    res_setelah_lewat = client.post("/auth/pin", json={"user_id": user_id, "pin": "9999"})
    assert res_setelah_lewat.status_code == 200


def test_kasir_nonaktif_ditolak_saat_login(client: TestClient) -> None:
    kasir = _buat_kasir(client, "Dewi", "1122")
    res_nonaktif = client.patch(
        f"/api/users/{kasir['id']}",
        json={"aktif": False},
        headers={"Authorization": "Bearer token-admin"},
    )
    assert res_nonaktif.status_code == 200

    res_login = client.post("/auth/pin", json={"user_id": kasir["id"], "pin": "1122"})
    assert res_login.status_code == 403


def test_login_pin_bersih_tidak_menulis_status_ke_firestore(fake_fb_auth) -> None:
    class UsersRepoSpy:
        writes = 0

        def get_user_by_id(self, user_id: str) -> dict:
            return {
                "id": user_id,
                "nama": "Sari",
                "aktif": True,
                "pin_hash": hash_pin("1357"),
            }

        def simpan_status_pin(self, user_id: str, gagal_pin: int, terkunci_sampai_ts: int | None) -> None:
            self.writes += 1

    users_repo = UsersRepoSpy()
    service = AuthService(
        users_repo=users_repo,
        fb_auth=fake_fb_auth,
        now_ts_fn=lambda: 1_700_000_000,
    )

    service.login_kasir_pin("kasir-1", "1357")

    assert users_repo.writes == 0
