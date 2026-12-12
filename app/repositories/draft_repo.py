# Akses koleksi kp_draft dengan transaksi atomik saat draft dipanggil kasir.
# Dipanggil oleh app/services/kasir_service.py.

from __future__ import annotations

import logging
from typing import Any

from app.repositories.base_repo import BaseFirestoreRepo
from app.repositories.firestore_client import get_firestore_db

logger = logging.getLogger(__name__)


def _claim_dengan_firestore_tx(db: Any, doc_ref: Any) -> dict[str, Any] | None:
    """Jalankan transaksi atomik Firestore (baca + hapus) agar tidak bisa diambil 2 kasir."""
    # FakeFirestore di pytest menyediakan run_in_transaction; Firestore asli memakai @firestore.transactional
    if hasattr(db, "run_in_transaction"):
        def _fn(tx: Any) -> dict[str, Any] | None:
            snap = doc_ref.get(transaction=tx)
            if not snap.exists:
                return None
            data = snap.to_dict() or {}
            data["id"] = snap.id
            tx.delete(doc_ref)
            return data
        return db.run_in_transaction(_fn)

    from firebase_admin import firestore

    transaction = db.transaction()

    @firestore.transactional
    def _tx_callback(tx: Any) -> dict[str, Any] | None:
        snap = doc_ref.get(transaction=tx)
        if not snap.exists:
            return None
        data = snap.to_dict() or {}
        data["id"] = snap.id
        tx.delete(doc_ref)
        return data

    return _tx_callback(transaction)


class DraftRepo:
    """Repository untuk koleksi kp_draft (Tahan Pesanan lintas perangkat)."""

    COLLECTION = "kp_draft"

    def __init__(self, db: Any | None = None) -> None:
        self._db = db or get_firestore_db()
        self._repo = BaseFirestoreRepo(self._db, self.COLLECTION)

    def list_drafts(self) -> list[dict[str, Any]]:
        """Ambil seluruh draft aktif, terbaru di awal."""
        docs = self._repo.list_docs()
        return sorted(docs, key=lambda item: int(item.get("ts", 0) or 0), reverse=True)

    def create_draft(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Simpan draft tahan pesanan baru ke kp_draft."""
        return self._repo.create_auto_doc(payload)

    def claim_draft_atomic(self, draft_id: str) -> dict[str, Any] | None:
        """Ambil dan hapus draft secara atomik; kembalikan None jika sudah diambil."""
        try:
            doc_ref = self._db.collection(self.COLLECTION).document(draft_id)
            return _claim_dengan_firestore_tx(self._db, doc_ref)
        except Exception as exc:
            logger.error("[draft_repo] Gagal transaksi ambil draft %s: %s", draft_id, exc)
            raise RuntimeError(
                f"[draft_repo.claim_draft_atomic] Gagal mengambil draft {draft_id}"
            ) from exc

    def delete_draft(self, draft_id: str) -> bool:
        """Hapus draft berdasarkan ID."""
        if self._repo.get_doc(draft_id) is None:
            return False
        self._repo.delete_doc(draft_id)
        return True
