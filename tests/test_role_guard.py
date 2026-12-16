# Pengujian pembatasan role (admin vs kasir), keamanan data kosong di Users, dan penghapusan admin_cred.
# Dijalankan lewat pytest.

from __future__ import annotations

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.repositories.app_repo import AppRepo
from app.repositories.users_repo import UsersRepo
from app.schemas.auth import SessionUser
from app.services.auth_service import AuthService, cek_izin_aksi
from tests.conftest import FakeFirebaseAuth, FakeFirestore


def test_users_endpoint_butuh_admin(client: TestClient) -> None:
    # Tanpa token -> 401
    assert client.get("/api/users").status_code == 401

    # Token tanpa role claim -> 403
    res_tanpa_role = client.get("/api/users", headers={"Authorization": "Bearer token-tanpa-role"})
    assert res_tanpa_role.status_code == 403

    # Token kasir -> 403
    res_kasir = client.get("/api/users", headers={"Authorization": "Bearer token-kasir"})
    assert res_kasir.status_code == 403
    res_kasir_post = client.post(
        "/api/users",
        json={"nama": "Baru", "pin": "1234"},
        headers={"Authorization": "Bearer token-kasir"},
    )
    assert res_kasir_post.status_code == 403


def test_halaman_dan_api_users_aman_saat_kosong(client: TestClient) -> None:
    res_api = client.get("/api/users", headers={"Authorization": "Bearer token-admin"})
    assert res_api.status_code == 200
    assert res_api.json() == []

    res_pilihan = client.get("/auth/kasir-options")
    assert res_pilihan.status_code == 200
    assert res_pilihan.json() == []

    res_html = client.get("/users")
    assert res_html.status_code == 200
    assert "Belum ada data kasir" in res_html.text


def test_kebijakan_izin_admin_dan_kasir() -> None:
    admin = SessionUser(uid="a1", role="admin", nama="Bos")
    kasir = SessionUser(uid="k1", role="kasir", nama="Budi", user_id="k1")

    # Khusus admin
    for aksi_admin in ("kelola_users", "kelola_atur", "edit_hapus_jual", "edit_hapus_beli", "edit_hapus_rekap", "edit_hapus_hutang", "edit_hapus_piutang"):
        assert cek_izin_aksi(admin, aksi_admin) is True
        assert cek_izin_aksi(kasir, aksi_admin) is False

    # Aksi yang diizinkan untuk kasir
    for aksi_kasir in ("catat_jual", "catat_beli", "catat_beli_hutang", "catat_kasbon", "terima_cicilan_piutang"):
        assert cek_izin_aksi(kasir, aksi_kasir) is True
        assert cek_izin_aksi(admin, aksi_kasir) is True


def test_admin_cred_ditolak_di_app_repo(fake_db: FakeFirestore) -> None:
    repo = AppRepo(db=fake_db)
    with pytest.raises(ValueError):
        repo.get_setting("admin_cred")
    with pytest.raises(ValueError):
        repo.save_setting("admin_cred", {"pin": "1234"})


def test_id_token_yang_tidak_dikenal_tetap_ditolak_sebagai_401() -> None:
    service = AuthService(users_repo=UsersRepo(db=FakeFirestore()), fb_auth=FakeFirebaseAuth())

    with pytest.raises(HTTPException) as exc_info:
        service.verifikasi_id_token("unknown-token")

    assert exc_info.value.status_code == 401


def test_gangguan_verifikasi_firebase_dilaporkan_sebagai_503() -> None:
    class UnavailableFirebaseAuth:
        def verify_id_token(self, token: str) -> dict:
            raise RuntimeError("certificate endpoint unreachable")

    service = AuthService(
        users_repo=UsersRepo(db=FakeFirestore()),
        fb_auth=UnavailableFirebaseAuth(),
    )

    with pytest.raises(HTTPException) as exc_info:
        service.verifikasi_id_token("token")

    assert exc_info.value.status_code == 503
