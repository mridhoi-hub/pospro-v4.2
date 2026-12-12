# Skema Pydantic v2 untuk manajemen menu dan kategori (kp_menu & kp_app/kategori).
# Dipanggil oleh app/routers/menu.py dan app/services/menu_service.py.

from __future__ import annotations

from pydantic import BaseModel, Field


class MenuItem(BaseModel):
    """Representasi item menu warung."""

    id: str
    nama: str
    harga: int
    kat: str
    ikon: str = "🍽️"
    aktif: bool = True


class MenuCreateRequest(BaseModel):
    """Payload tambah menu baru oleh admin."""

    nama: str = Field(..., min_length=1, max_length=80)
    harga: int = Field(..., gt=0, le=100_000_000)
    kat: str = Field(..., min_length=1, max_length=40)
    ikon: str = Field(default="🍽️", min_length=1, max_length=16)


class MenuUpdateRequest(BaseModel):
    """Payload ubah menu oleh admin."""

    nama: str | None = Field(default=None, min_length=1, max_length=80)
    harga: int | None = Field(default=None, gt=0, le=100_000_000)
    kat: str | None = Field(default=None, min_length=1, max_length=40)
    ikon: str | None = Field(default=None, min_length=1, max_length=16)
    aktif: bool | None = None


class KategoriRequest(BaseModel):
    """Payload tambah kategori menu."""

    nama: str = Field(..., min_length=1, max_length=40)


class MenuBundleResponse(BaseModel):
    """Respons gabungan kategori dan daftar menu untuk polling 5 detik."""

    kategori: list[str]
    menu: list[MenuItem]
