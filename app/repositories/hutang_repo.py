# Akses koleksi kp_hutang untuk pencatatan hutang warung ke supplier.
# Dipanggil oleh app/services/hutang_piutang.py.

from __future__ import annotations

from typing import Any

from app.repositories.base_repo import BaseFirestoreRepo
from app.repositories.firestore_client import get_firestore_db


class HutangRepo:
    """Repository untuk koleksi kp_hutang."""

    COLLECTION = "kp_hutang"

    def __init__(self, db: Any | None = None) -> None:
        self._repo = BaseFirestoreRepo(db or get_firestore_db(), self.COLLECTION)

    def list_hutang(self) -> list[dict[str, Any]]:
        """Ambil seluruh catatan hutang diurutkan terbaru."""
        docs = self._repo.list_docs()
        return sorted(docs, key=lambda d: (str(d.get("tanggal", "")), int(d.get("ts", 0) or 0)), reverse=True)

    def get_hutang_by_id(self, hutang_id: str) -> dict[str, Any] | None:
        """Ambil satu dokumen hutang berdasarkan ID."""
        return self._repo.get_doc(hutang_id)

    def create_hutang(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Simpan hutang baru ke kp_hutang."""
        return self._repo.create_auto_doc(payload)

    def update_hutang(self, hutang_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
        """Perbarui field dokumen hutang lalu kembalikan data terbaru."""
        existing = self._repo.get_doc(hutang_id)
        if existing is None:
            return None
        if fields:
            self._repo.update_doc(hutang_id, fields)
        return {**existing, **fields, "id": hutang_id}

    def delete_hutang(self, hutang_id: str) -> bool:
        """Hapus dokumen hutang berdasarkan ID."""
        if self._repo.get_doc(hutang_id) is None:
            return False
        self._repo.delete_doc(hutang_id)
        return True
