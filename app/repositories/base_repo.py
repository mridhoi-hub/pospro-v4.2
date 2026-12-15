# Pembantu dasar operasi CRUD Firestore untuk menjaga kode repository tetap ringkas.
# Dipanggil oleh repository spesifik seperti users_repo dan app_repo.

from __future__ import annotations

import logging
from typing import Any

from app.repositories.firestore_access import (
    firestore_cached_get,
    firestore_cached_query,
    firestore_delete,
    firestore_get,
    firestore_query,
    firestore_set,
    firestore_update,
)

logger = logging.getLogger(__name__)

_DEFAULT_CACHE_TTL = {
    "kp_app": 3600,
    "kp_menu": 600,
    "kp_users": 60,
    "kp_rekap": 60,
    "kp_jual": 60,
    "kp_beli": 60,
    "kp_hutang": 60,
    "kp_piutang": 60,
    "kp_draft": 0,
}


class BaseFirestoreRepo:
    """Wrapper ringan di atas satu koleksi Firestore."""

    def __init__(self, db: Any, collection_name: str) -> None:
        self.db = db
        self.collection_name = collection_name

    def _col(self) -> Any:
        return self.db.collection(self.collection_name)

    def get_doc(
        self, doc_id: str, cache_ttl: float | None = None
    ) -> dict[str, Any] | None:
        """Ambil satu dokumen berdasarkan ID, kembalikan None jika tidak ada."""
        try:
            ttl = _DEFAULT_CACHE_TTL.get(self.collection_name, 60) if cache_ttl is None else cache_ttl

            def load() -> dict[str, Any] | None:
                snap = firestore_get(self._col().document(doc_id))
                if not snap.exists:
                    return None
                data = snap.to_dict() or {}
                data["id"] = snap.id
                return data

            return firestore_cached_get(
                self.db, self.collection_name, doc_id, ttl, load
            )
        except Exception as exc:
            logger.error("[base_repo] Gagal baca %s/%s: %s", self.collection_name, doc_id, exc)
            raise RuntimeError(
                f"[base_repo.get_doc] Gagal membaca {self.collection_name}/{doc_id}"
            ) from exc

    def list_docs(
        self,
        order_field: str | None = None,
        *,
        limit: int | None = None,
        descending: bool = False,
        cache_ttl: float | None = None,
    ) -> list[dict[str, Any]]:
        """Ambil seluruh dokumen pada koleksi, aman saat koleksi kosong."""
        try:
            ttl = _DEFAULT_CACHE_TTL.get(self.collection_name, 60) if cache_ttl is None else cache_ttl

            def load() -> list[dict[str, Any]]:
                query = self._col()
                if order_field:
                    direction = "DESCENDING" if descending else "ASCENDING"
                    query = query.order_by(order_field, direction=direction)
                if limit is not None:
                    query = query.limit(limit)
                hasil: list[dict[str, Any]] = []
                for snap in firestore_query(query):
                    data = snap.to_dict() or {}
                    data["id"] = snap.id
                    hasil.append(data)
                return hasil

            return firestore_cached_query(
                self.db,
                self.collection_name,
                (order_field, descending, limit),
                ttl,
                load,
            )
        except Exception as exc:
            logger.error("[base_repo] Gagal list %s: %s", self.collection_name, exc)
            raise RuntimeError(
                f"[base_repo.list_docs] Gagal mengambil daftar {self.collection_name}"
            ) from exc

    def set_doc(self, doc_id: str, payload: dict[str, Any], merge: bool = False) -> dict[str, Any]:
        """Simpan dokumen dengan ID tertentu."""
        try:
            firestore_set(
                self._col().document(doc_id),
                payload,
                merge=merge,
                db=self.db,
                collection=self.collection_name,
            )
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
            firestore_set(
                ref,
                payload,
                db=self.db,
                collection=self.collection_name,
            )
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
            firestore_update(
                self._col().document(doc_id),
                fields,
                db=self.db,
                collection=self.collection_name,
            )
        except Exception as exc:
            logger.error("[base_repo] Gagal update %s/%s: %s", self.collection_name, doc_id, exc)
            raise RuntimeError(
                f"[base_repo.update_doc] Gagal memperbarui {self.collection_name}/{doc_id}"
            ) from exc

    def delete_doc(self, doc_id: str) -> None:
        """Hapus satu dokumen berdasarkan ID."""
        try:
            firestore_delete(
                self._col().document(doc_id),
                db=self.db,
                collection=self.collection_name,
            )
        except Exception as exc:
            logger.error("[base_repo] Gagal hapus %s/%s: %s", self.collection_name, doc_id, exc)
            raise RuntimeError(
                f"[base_repo.delete_doc] Gagal menghapus {self.collection_name}/{doc_id}"
            ) from exc
