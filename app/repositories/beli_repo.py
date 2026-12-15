# Akses koleksi kp_beli untuk pencatatan dan riwayat pengeluaran.
# Dipanggil oleh app/services/beli_service.py dan tahap hutang/laporan.

from __future__ import annotations

from typing import Any

from app.repositories.base_repo import BaseFirestoreRepo
from app.repositories.firestore_client import get_firestore_db


def _tanggal_beli(doc: dict[str, Any]) -> str:
    return str(doc.get("tgl") or doc.get("tanggal") or doc.get("beliTgl") or "")


class BeliRepo:
    """Repository untuk koleksi kp_beli."""

    COLLECTION = "kp_beli"

    def __init__(self, db: Any | None = None) -> None:
        self._repo = BaseFirestoreRepo(db or get_firestore_db(), self.COLLECTION)

    def list_beli(self) -> list[dict[str, Any]]:
        """Ambil daftar pengeluaran terbaru lebih dulu."""
        docs = self._repo.list_docs()
        return sorted(
            docs,
            key=lambda d: (
                _tanggal_beli(d),
                int(d.get("ts", 0) or 0),
            ),
            reverse=True,
        )

    def get_beli_by_id(self, beli_id: str) -> dict[str, Any] | None:
        """Ambil satu dokumen pengeluaran berdasarkan ID."""
        return self._repo.get_doc(beli_id)

    def create_beli(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Simpan baris pengeluaran baru ke kp_beli."""
        return self._repo.create_auto_doc(payload)

    def update_beli(self, beli_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
        """Perbarui field pengeluaran dan kembalikan dokumen terbaru."""
        existing = self._repo.get_doc(beli_id)
        if existing is None:
            return None
        if fields:
            self._repo.update_doc(beli_id, fields)
        return {**existing, **fields, "id": beli_id}

    def delete_beli(self, beli_id: str) -> bool:
        """Hapus satu catatan pengeluaran."""
        if self._repo.get_doc(beli_id) is None:
            return False
        self._repo.delete_doc(beli_id)
        return True
