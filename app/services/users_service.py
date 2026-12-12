# Layanan manajemen kasir (kp_users) dengan hashing PIN bcrypt di server.
# Dipanggil oleh app/routers/users.py dan app/services/auth_service.py.

from __future__ import annotations

from typing import Any

import bcrypt

from app.config import format_tgl_wib, timestamp_detik_sekarang
from app.repositories.users_repo import UsersRepo
from app.schemas.auth import KasirPilihan
from app.schemas.users import UserCreateRequest, UserPublik, UserUpdateRequest


def hash_pin(pin: str) -> str:
    """Hash PIN 4 digit memakai bcrypt sebelum disimpan ke Firestore."""
    hashed = bcrypt.hashpw(pin.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verifikasi_pin_hash(pin: str, pin_hash: str) -> bool:
    """Cocokkan PIN input dengan bcrypt hash tersimpan tanpa mengekspos hash."""
    if not pin_hash:
        return False
    try:
        return bcrypt.checkpw(pin.encode("utf-8"), pin_hash.encode("utf-8"))
    except ValueError:
        return False


def ke_user_publik(doc: dict[str, Any]) -> UserPublik:
    """Konversi dokumen kp_users ke DTO publik (menghapus pin_hash)."""
    return UserPublik(
        id=str(doc.get("id", "")),
        nama=str(doc.get("nama", "")),
        aktif=bool(doc.get("aktif", True)),
        gagal_pin=int(doc.get("gagal_pin", 0) or 0),
        terkunci_sampai_ts=doc.get("terkunci_sampai_ts"),
        dibuat_tgl=str(doc.get("dibuat_tgl", "")),
        dibuat_ts=int(doc.get("dibuat_ts", 0) or 0),
    )


class UsersService:
    """Logika CRUD kasir pada koleksi kp_users."""

    def __init__(self, repo: UsersRepo | None = None) -> None:
        self._repo = repo or UsersRepo()

    def list_kasir_publik(self) -> list[UserPublik]:
        """Ambil daftar seluruh kasir tanpa hash PIN; aman jika koleksi kosong."""
        docs = self._repo.list_users()
        return [ke_user_publik(doc) for doc in docs]

    def list_kasir_aktif_pilihan(self) -> list[KasirPilihan]:
        """Ambil daftar kasir aktif saja (id & nama) untuk layar login PIN."""
        docs = self._repo.list_users()
        return [
            KasirPilihan(id=str(doc["id"]), nama=str(doc.get("nama", "")))
            for doc in docs
            if bool(doc.get("aktif", True))
        ]

    def create_kasir(self, payload: UserCreateRequest) -> UserPublik:
        """Buat akun kasir baru dengan PIN terenkripsi bcrypt."""
        nama_bersih = payload.nama.strip()
        if not nama_bersih:
            raise ValueError("[users_service.create_kasir] Nama kasir wajib diisi")

        data = {
            "nama": nama_bersih,
            "pin_hash": hash_pin(payload.pin),
            "aktif": payload.aktif,
            "gagal_pin": 0,
            "terkunci_sampai_ts": None,
            "dibuat_tgl": format_tgl_wib(),
            "dibuat_ts": timestamp_detik_sekarang(),
        }
        dibuat = self._repo.create_user(data)
        return ke_user_publik(dibuat)

    def update_kasir(self, user_id: str, payload: UserUpdateRequest) -> UserPublik | None:
        """Perbarui nama, PIN, status aktif, atau buka kunci lockout kasir."""
        fields: dict[str, Any] = {}
        if payload.nama is not None:
            nama_bersih = payload.nama.strip()
            if not nama_bersih:
                raise ValueError("[users_service.update_kasir] Nama kasir tidak boleh kosong")
            fields["nama"] = nama_bersih
        if payload.pin is not None:
            fields["pin_hash"] = hash_pin(payload.pin)
        if payload.aktif is not None:
            fields["aktif"] = payload.aktif
        if payload.reset_kunci:
            fields["gagal_pin"] = 0
            fields["terkunci_sampai_ts"] = None

        updated = self._repo.update_user(user_id, fields)
        if updated is None:
            return None
        return ke_user_publik(updated)

    def delete_kasir(self, user_id: str) -> bool:
        """Hapus akun kasir berdasarkan ID."""
        return self._repo.delete_user(user_id)
