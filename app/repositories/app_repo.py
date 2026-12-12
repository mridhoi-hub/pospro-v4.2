# Akses koleksi kp_app untuk pengaturan profil toko dan format struk.
# Catatan keamanan: dokumen admin_cred sengaja dihapus dan dilarang disimpan di sini.

from __future__ import annotations

from typing import Any

from app.repositories.base_repo import BaseFirestoreRepo
from app.repositories.firestore_client import get_firestore_db


class AppRepo:
    """Repository untuk koleksi kp_app (pengaturan warung, tanpa kredensial admin)."""

    COLLECTION = "kp_app"
    DOKUMEN_DILARANG = {"admin_cred"}

    def __init__(self, db: Any | None = None) -> None:
        self._repo = BaseFirestoreRepo(db or get_firestore_db(), self.COLLECTION)

    def get_setting(self, doc_id: str) -> dict[str, Any] | None:
        """Ambil dokumen pengaturan warung (menolak akses admin_cred)."""
        if doc_id in self.DOKUMEN_DILARANG:
            raise ValueError("[app_repo.get_setting] Dokumen admin_cred sudah dihapus")
        return self._repo.get_doc(doc_id)

    def save_setting(self, doc_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Simpan dokumen pengaturan warung (menolak penyimpanan admin_cred)."""
        if doc_id in self.DOKUMEN_DILARANG:
            raise ValueError("[app_repo.save_setting] Penyimpanan admin_cred dilarang")
        return self._repo.set_doc(doc_id, payload, merge=True)
