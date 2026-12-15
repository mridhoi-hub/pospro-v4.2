# Akses koleksi kp_users untuk manajemen kasir dan status lockout PIN.
# Dipanggil oleh users_service dan auth_service.

from __future__ import annotations

from typing import Any

from app.repositories.base_repo import BaseFirestoreRepo
from app.repositories.firestore_client import get_firestore_db


class UsersRepo:
    """Repository untuk koleksi kp_users."""

    COLLECTION = "kp_users"

    def __init__(self, db: Any | None = None) -> None:
        self._repo = BaseFirestoreRepo(db or get_firestore_db(), self.COLLECTION)

    def list_users(self) -> list[dict[str, Any]]:
        """Daftar seluruh kasir diurutkan berdasarkan nama."""
        users = self._repo.list_docs()
        return sorted(users, key=lambda item: str(item.get("nama", "")).lower())

    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        """Ambil satu dokumen kasir beserta pin_hash (hanya untuk server)."""
        return self._repo.get_doc(user_id)

    def create_user(self, data: dict[str, Any]) -> dict[str, Any]:
        """Simpan kasir baru ke koleksi kp_users."""
        return self._repo.create_auto_doc(data)

    def update_user(self, user_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
        """Perbarui data kasir lalu kembalikan dokumen terbaru."""
        existing = self._repo.get_doc(user_id)
        if existing is None:
            return None
        if fields:
            self._repo.update_doc(user_id, fields)
        return {**existing, **fields, "id": user_id}

    def delete_user(self, user_id: str) -> bool:
        """Hapus kasir berdasarkan ID, kembalikan False jika tidak ditemukan."""
        if self._repo.get_doc(user_id) is None:
            return False
        self._repo.delete_doc(user_id)
        return True

    def simpan_status_pin(
        self,
        user_id: str,
        gagal_pin: int,
        terkunci_sampai_ts: int | None,
    ) -> None:
        """Catat jumlah gagal PIN dan timestamp kunci di Firestore."""
        self._repo.update_doc(
            user_id,
            {
                "gagal_pin": gagal_pin,
                "terkunci_sampai_ts": terkunci_sampai_ts,
            },
        )
