# Skema Pydantic v2 untuk pengaturan profil warung, modal mati, dan layout struk (kp_app/profil).
# Dipanggil oleh app/routers/atur.py dan app/services/atur_service.py.

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ProfilWarungSchema(BaseModel):
    """Pengaturan profil warung dan layout cetak struk pada kp_app/profil."""

    nama: str = Field(default="POSPro Warung", min_length=1, max_length=80)
    alamat: str = Field(default="", max_length=150)
    ucapan: str = Field(default="Terima kasih!", max_length=120)
    modal: int = Field(default=0, ge=0, le=5_000_000_000)
    logo: str = Field(default="", max_length=80)
    subheader: str = Field(default="", max_length=150)
    footer: str = Field(default="", max_length=120)
    print_lebar: Literal["58", "80"] = "58"
    print_font: Literal["small", "medium", "large"] = "medium"
    print_waktu: bool = True
    print_metode: bool = True
    print_notes: bool = True
    print_kasir: bool = True
    print_autocut: bool = True
    print_feed: int = Field(default=3, ge=1, le=8)
    print_ble_mode: Literal["universal", "fast"] = "universal"
