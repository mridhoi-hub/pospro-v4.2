# Router API menu & kategori untuk polling 5 detik dan pengelolaan oleh admin.
# Dipanggil oleh static/js/menu.js dan halaman setting pada tahap berikutnya.

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from app.schemas.auth import SessionUser
from app.schemas.common import PesanResponse
from app.schemas.menu import (
    KategoriRequest,
    MenuBundleResponse,
    MenuCreateRequest,
    MenuItem,
    MenuUpdateRequest,
)
from app.services.auth_service import require_admin, require_staff
from app.services.menu_service import MenuService

router = APIRouter(tags=["menu"])


def get_menu_service() -> MenuService:
    """Dependency factory agar mudah di-override pada pytest."""
    return MenuService()


@router.get("/api/menu", response_model=MenuBundleResponse)
def get_menu_bundle(
    hanya_aktif: bool = Query(default=False),
    _staff: SessionUser = Depends(require_staff),
    menu_service: MenuService = Depends(get_menu_service),
) -> MenuBundleResponse:
    """Ambil kategori dan daftar menu (dipakai grid kasir & polling 5 detik)."""
    return menu_service.get_bundle(hanya_aktif=hanya_aktif)


@router.post("/api/menu", response_model=MenuItem, status_code=status.HTTP_201_CREATED)
def create_menu(
    payload: MenuCreateRequest,
    _admin: SessionUser = Depends(require_admin),
    menu_service: MenuService = Depends(get_menu_service),
) -> MenuItem:
    """Tambah menu baru (khusus admin)."""
    return menu_service.tambah_menu(payload)


@router.patch("/api/menu/{menu_id}", response_model=MenuItem)
def update_menu(
    menu_id: str,
    payload: MenuUpdateRequest,
    _admin: SessionUser = Depends(require_admin),
    menu_service: MenuService = Depends(get_menu_service),
) -> MenuItem:
    """Ubah harga, nama, kategori, ikon, atau status menu (khusus admin)."""
    return menu_service.ubah_menu(menu_id, payload)


@router.delete("/api/menu/{menu_id}", response_model=PesanResponse)
def delete_menu(
    menu_id: str,
    _admin: SessionUser = Depends(require_admin),
    menu_service: MenuService = Depends(get_menu_service),
) -> PesanResponse:
    """Hapus menu dari kp_menu (khusus admin)."""
    menu_service.hapus_menu(menu_id)
    return PesanResponse(pesan="Menu berhasil dihapus")


@router.post("/api/kategori", response_model=list[str], status_code=status.HTTP_201_CREATED)
def create_kategori(
    payload: KategoriRequest,
    _admin: SessionUser = Depends(require_admin),
    menu_service: MenuService = Depends(get_menu_service),
) -> list[str]:
    """Tambah kategori menu baru (khusus admin)."""
    return menu_service.tambah_kategori(payload.nama)


@router.delete("/api/kategori/{nama}", response_model=list[str])
def delete_kategori(
    nama: str,
    _admin: SessionUser = Depends(require_admin),
    menu_service: MenuService = Depends(get_menu_service),
) -> list[str]:
    """Hapus kategori jika tidak ada menu di dalamnya (khusus admin)."""
    return menu_service.hapus_kategori(nama)
