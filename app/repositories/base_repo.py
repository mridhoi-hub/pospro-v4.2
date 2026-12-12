# Pembantu dasar operasi CRUD Firestore untuk menjaga kode repository tetap ringkas.
# Dipanggil oleh repository spesifik seperti users_repo dan app_repo.

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


class BaseFirestoreRepo:
    """Wrapper ringan di atas satu koleksi Firestore."""

    def __init__(self, db: Any, collection_name: str) -> None:
        self.db = db
        self.collection_name = collection_name

    def _col(self) -> Any:
        return self.db.collection(self.collection_name)

    def get_doc(self, doc_id: str) -> dict[str, Any] | None:
        """Ambil satu dokumen berdasarkan ID, kembalikan None jika tidak ada."""
        try:
            snap = self._col().document(doc_id).get()
            if not snap.exists:
                return None
            data = snap.to_dict() or {}
            data["id"] = snap.id
            return data
        except Exception as exc:
            logger.error("[base_repo] Gagal baca %s/%s: %s", self.collection_name, doc_id, exc)
            raise RuntimeError(
                f"[base_repo.get_doc] Gagal membaca {self.collection_name}/{doc_id}"
            ) from exc

    def list_docs(self, order_field: str | None = None) -> list[dict[str, Any]]:
        """Ambil seluruh dokumen pada koleksi, aman saat koleksi kosong."""
        try:
            query = self._col().order_by(order_field) if order_field else self._col()
            hasil: list[dict[str, Any]] = []
            for snap in query.stream():
                data = snap.to_dict() or {}
                data["id"] = snap.id
                hasil.append(data)
            return hasil
        except Exception as exc:
            logger.error("[base_repo] Gagal list %s: %s", self.collection_name, exc)
            raise RuntimeError(
                f"[base_repo.list_docs] Gagal mengambil daftar {self.collection_name}"
            ) from exc

    def set_doc(self, doc_id: str, payload: dict[str, Any], merge: bool = False) -> dict[str, Any]:
        """Simpan dokumen dengan ID tertentu."""
        try:
            self._col().document(doc_id).set(payload, merge=merge)
            hasil = dict(payload)
            hasil["id"] = doc_id
            return hasil
        except Exception as exc:
            logger.error("[base_repo] Gagal simpan %s/%s: %s", self.collection_name, doc_id, exc)
            raise RuntimeError(
                f"[base_repo.set_doc] Gagal menyimpan {self.collection_name}/{doc_id}"
            ) from exc

    def create_auto_doc(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Buat dokumen baru dengan ID otomatis dari Firestore."""
        try:
            ref = self._col().document()
            ref.set(payload)
            hasil = dict(payload)
            hasil["id"] = ref.id
            return hasil
        except Exception as exc:
            logger.error("[base_repo] Gagal tambah %s: %s", self.collection_name, exc)
            raise RuntimeError(
                f"[base_repo.create_auto_doc] Gagal membuat dokumen di {self.collection_name}"
            ) from exc

    def update_doc(self, doc_id: str, fields: dict[str, Any]) -> None:
        """Perbarui sebagian field dokumen."""
        try:
            self._col().document(doc_id).update(fields)
        except Exception as exc:
            logger.error("[base_repo] Gagal update %s/%s: %s", self.collection_name, doc_id, exc)
            raise RuntimeError(
                f"[base_repo.update_doc] Gagal memperbarui {self.collection_name}/{doc_id}"
            ) from exc

    def delete_doc(self, doc_id: str) -> None:
        """Hapus satu dokumen berdasarkan ID."""
        try:
            self._col().document(doc_id).delete()
        except Exception as exc:
            logger.error("[base_repo] Gagal hapus %s/%s: %s", self.collection_name, doc_id, exc)
            raise RuntimeError(
                f"[base_repo.delete_doc] Gagal menghapus {self.collection_name}/{doc_id}"
            ) from exc
