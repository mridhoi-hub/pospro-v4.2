# Akses koleksi kp_menu dan dokumen kp_app/kategori di Firestore.
# Dipanggil oleh app/services/menu_service.py dan app/services/kasir_service.py.

from __future__ import annotations

from typing import Any

from app.repositories.base_repo import BaseFirestoreRepo
from app.repositories.firestore_client import get_firestore_db

DEFAULT_KATEGORI = ["Makanan", "Minuman", "Snack"]


class MenuRepo:
    """Repository untuk menu (kp_menu) dan daftar kategori (kp_app/kategori)."""

    COLLECTION = "kp_menu"
    APP_COLLECTION = "kp_app"
    KATEGORI_DOC = "kategori"

    def __init__(self, db: Any | None = None) -> None:
        self._db = db or get_firestore_db()
        self._menu_repo = BaseFirestoreRepo(self._db, self.COLLECTION)
        self._app_repo = BaseFirestoreRepo(self._db, self.APP_COLLECTION)

    def list_menu(self) -> list[dict[str, Any]]:
        """Ambil seluruh menu diurutkan berdasarkan nama atau id numerik lama."""
        docs = self._menu_repo.list_docs()
        return sorted(docs, key=lambda item: (str(item.get("kat", "")), str(item.get("nama", "")).lower()))

    def get_menu_by_id(self, menu_id: str) -> dict[str, Any] | None:
        """Cari menu berdasar doc id, atau fallback doc id lama 'menu_{id}'."""
        doc = self._menu_repo.get_doc(menu_id)
        if doc is not None:
            return doc
        if not menu_id.startswith("menu_"):
            return self._menu_repo.get_doc(f"menu_{menu_id}")
        return None

    def get_menu_map(self) -> dict[str, dict[str, Any]]:
        """Peta cepat id -> dokumen menu untuk validasi harga di server."""
        peta: dict[str, dict[str, Any]] = {}
        for item in self._menu_repo.list_docs():
            doc_id = str(item.get("id", ""))
            peta[doc_id] = item
            if doc_id.startswith("menu_"):
                peta[doc_id.removeprefix("menu_")] = item
        return peta

    def create_menu(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Simpan menu baru ke kp_menu."""
        return self._menu_repo.create_auto_doc(payload)

    def update_menu(self, menu_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
        """Perbarui menu; kembalikan None jika tidak ditemukan."""
        existing = self.get_menu_by_id(menu_id)
        if existing is None:
            return None
        target_id = str(existing["id"])
        if fields:
            self._menu_repo.update_doc(target_id, fields)
        return {**existing, **fields, "id": target_id}

    def delete_menu(self, menu_id: str) -> bool:
        """Hapus menu dari kp_menu."""
        existing = self.get_menu_by_id(menu_id)
        if existing is None:
            return False
        self._menu_repo.delete_doc(str(existing["id"]))
        return True

    def get_kategori(self) -> list[str]:
        """Ambil daftar kategori dari kp_app/kategori."""
        doc = self._app_repo.get_doc(self.KATEGORI_DOC)
        if not doc or not isinstance(doc.get("list"), list):
            return list(DEFAULT_KATEGORI)
        return [str(k) for k in doc["list"] if str(k).strip()]

    def save_kategori(self, kategori_list: list[str]) -> list[str]:
        """Simpan daftar kategori terbaru ke kp_app/kategori."""
        self._app_repo.set_doc(self.KATEGORI_DOC, {"list": kategori_list}, merge=False)
        return kategori_list
