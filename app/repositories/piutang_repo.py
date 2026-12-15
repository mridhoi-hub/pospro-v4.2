# Akses koleksi kp_piutang untuk pencatatan kasbon / piutang pelanggan.
# Dipanggil oleh app/services/hutang_piutang.py.

from __future__ import annotations

from typing import Any

from app.repositories.base_repo import BaseFirestoreRepo
from app.repositories.firestore_client import get_firestore_db


class PiutangRepo:
    """Repository untuk koleksi kp_piutang."""

    COLLECTION = "kp_piutang"

    def __init__(self, db: Any | None = None) -> None:
        self._repo = BaseFirestoreRepo(db or get_firestore_db(), self.COLLECTION)

    def list_piutang(self) -> list[dict[str, Any]]:
        """Ambil seluruh catatan piutang diurutkan terbaru."""
        docs = self._repo.list_docs()
        return sorted(docs, key=lambda d: (str(d.get("tanggal", "")), int(d.get("ts", 0) or 0)), reverse=True)

    def get_piutang_by_id(self, piutang_id: str) -> dict[str, Any] | None:
        """Ambil satu dokumen piutang berdasarkan ID."""
        return self._repo.get_doc(piutang_id)

    def create_piutang(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Simpan piutang baru ke kp_piutang."""
        return self._repo.create_auto_doc(payload)

    def update_piutang(self, piutang_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
        """Perbarui field dokumen piutang lalu kembalikan data terbaru."""
        existing = self._repo.get_doc(piutang_id)
        if existing is None:
            return None
        if fields:
            self._repo.update_doc(piutang_id, fields)
        return {**existing, **fields, "id": piutang_id}

    def delete_piutang(self, piutang_id: str) -> bool:
        """Hapus dokumen piutang berdasarkan ID."""
        if self._repo.get_doc(piutang_id) is None:
            return False
        self._repo.delete_doc(piutang_id)
        return True
