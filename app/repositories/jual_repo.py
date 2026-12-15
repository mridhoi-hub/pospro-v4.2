# Akses koleksi kp_jual untuk penyimpanan transaksi penjualan POS.
# Dipanggil oleh app/services/kasir_service.py dan tahap laporan/rekap selanjutnya.

from __future__ import annotations

from typing import Any

from app.repositories.base_repo import BaseFirestoreRepo
from app.repositories.firestore_client import get_firestore_db


class JualRepo:
    """Repository untuk koleksi kp_jual."""

    COLLECTION = "kp_jual"

    def __init__(self, db: Any | None = None) -> None:
        self._repo = BaseFirestoreRepo(db or get_firestore_db(), self.COLLECTION)

    def create_jual(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Simpan transaksi penjualan baru ke kp_jual."""
        return self._repo.create_auto_doc(payload)

    def get_jual_by_id(self, jual_id: str) -> dict[str, Any] | None:
        """Ambil satu transaksi penjualan berdasarkan ID."""
        return self._repo.get_doc(jual_id)

    def list_jual(self) -> list[dict[str, Any]]:
        """Ambil riwayat penjualan terbaru lebih dulu."""
        docs = self._repo.list_docs()
        return sorted(docs, key=lambda item: int(item.get("ts", 0) or 0), reverse=True)

    def update_jual(self, jual_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
        """Perbarui field transaksi penjualan dan kembalikan dokumen terbaru."""
        existing = self._repo.get_doc(jual_id)
        if existing is None:
            return None
        if fields:
            self._repo.update_doc(jual_id, fields)
        return {**existing, **fields, "id": jual_id}

    def delete_jual(self, jual_id: str) -> bool:
        """Hapus transaksi penjualan berdasarkan ID."""
        if self._repo.get_doc(jual_id) is None:
            return False
        self._repo.delete_doc(jual_id)
        return True
