# Layanan manajemen kategori dan menu warung (kp_menu & kp_app/kategori).
# Dipanggil oleh app/routers/menu.py.

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from app.repositories.menu_repo import MenuRepo
from app.schemas.menu import (
    MenuBundleResponse,
    MenuCreateRequest,
    MenuItem,
    MenuUpdateRequest,
)


def _ke_menu_item(doc: dict[str, Any]) -> MenuItem:
    """Konversi dokumen kp_menu (format lama/baru) ke DTO MenuItem."""
    return MenuItem(
        id=str(doc.get("id", "")),
        nama=str(doc.get("nama", "")),
        harga=int(doc.get("harga", 0) or 0),
        kat=str(doc.get("kat", "Lainnya")),
        ikon=str(doc.get("ikon", "🍽️")),
        aktif=bool(doc.get("aktif", True)),
    )


class MenuService:
    """Logika daftar dan pengelolaan menu serta kategori."""

    def __init__(self, repo: MenuRepo | None = None) -> None:
        self._repo = repo or MenuRepo()

    def get_bundle(self, hanya_aktif: bool = False) -> MenuBundleResponse:
        """Ambil daftar kategori dan menu untuk grid kasir & polling 5 detik."""
        kategori = self._repo.get_kategori()
        docs = self._repo.list_menu()
        items = [_ke_menu_item(d) for d in docs]
        if hanya_aktif:
            items = [item for item in items if item.aktif]
        return MenuBundleResponse(kategori=kategori, menu=items)

    def tambah_menu(self, payload: MenuCreateRequest) -> MenuItem:
        """Tambah item menu baru oleh admin."""
        nama_bersih = payload.nama.strip()
        kat_bersih = payload.kat.strip()
        if not nama_bersih:
            raise HTTPException(status_code=400, detail="[menu_service.tambah_menu] Nama menu wajib diisi")
        data = {
            "nama": nama_bersih,
            "harga": int(payload.harga),
            "kat": kat_bersih,
            "ikon": payload.ikon.strip() or "🍽️",
            "aktif": True,
        }
        dibuat = self._repo.create_menu(data)
        return _ke_menu_item(dibuat)

    def ubah_menu(self, menu_id: str, payload: MenuUpdateRequest) -> MenuItem:
        """Perbarui atribut menu yang ada."""
        fields: dict[str, Any] = {}
        if payload.nama is not None:
            fields["nama"] = payload.nama.strip()
        if payload.harga is not None:
            fields["harga"] = int(payload.harga)
        if payload.kat is not None:
            fields["kat"] = payload.kat.strip()
        if payload.ikon is not None:
            fields["ikon"] = payload.ikon.strip() or "🍽️"
        if payload.aktif is not None:
            fields["aktif"] = payload.aktif

        updated = self._repo.update_menu(menu_id, fields)
        if updated is None:
            raise HTTPException(status_code=404, detail="[menu_service.ubah_menu] Menu tidak ditemukan")
        return _ke_menu_item(updated)

    def hapus_menu(self, menu_id: str) -> None:
        """Hapus menu berdasarkan ID."""
        if not self._repo.delete_menu(menu_id):
            raise HTTPException(status_code=404, detail="[menu_service.hapus_menu] Menu tidak ditemukan")

    def tambah_kategori(self, nama: str) -> list[str]:
        """Tambah kategori baru jika belum ada."""
        nama_bersih = nama.strip()
        if not nama_bersih:
            raise HTTPException(status_code=400, detail="[menu_service.tambah_kategori] Nama kategori kosong")
        kategori = self._repo.get_kategori()
        if nama_bersih in kategori:
            raise HTTPException(status_code=409, detail="[menu_service.tambah_kategori] Kategori sudah ada")
        kategori.append(nama_bersih)
        return self._repo.save_kategori(kategori)

    def hapus_kategori(self, nama: str) -> list[str]:
        """Hapus kategori jika tidak sedang dipakai oleh menu mana pun."""
        if any(str(m.get("kat", "")) == nama for m in self._repo.list_menu()):
            raise HTTPException(
                status_code=409,
                detail="[menu_service.hapus_kategori] Masih ada menu pada kategori ini",
            )
        kategori = [k for k in self._repo.get_kategori() if k != nama]
        return self._repo.save_kategori(kategori)
