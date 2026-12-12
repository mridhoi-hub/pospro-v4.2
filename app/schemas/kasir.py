# Skema Pydantic v2 untuk keranjang kasir, draft tahan pesanan (kp_draft), dan penjualan (kp_jual).
# Dipanggil oleh app/routers/kasir.py dan app/services/kasir_service.py.

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ItemPesananInput(BaseModel):
    """Item yang dikirim browser; harga selalu dihitung ulang di server dari kp_menu."""

    menu_id: str = Field(..., min_length=1, max_length=120)
    qty: int = Field(..., ge=1, le=999)
    notes: str = Field(default="", max_length=120)


class ItemPesananTersimpan(BaseModel):
    """Item yang sudah tervalidasi harga dan subtotalnya di server."""

    menu_id: str
    ikon: str
    nama: str
    harga: int
    qty: int
    subtotal: int
    notes: str = ""


class DraftCreateRequest(BaseModel):
    """Payload simpan draft tahan pesanan ke kp_draft."""

    label: str = Field(default="", max_length=40)
    items: list[ItemPesananInput] = Field(..., min_length=1)


class DraftItemResponse(BaseModel):
    """Representasi draft pesanan di koleksi kp_draft."""

    id: str
    label: str
    items: list[ItemPesananTersimpan]
    total: int
    tgl: str
    waktu: str
    ts: int
    dibuat_oleh: str


class JualCreateRequest(BaseModel):
    """Payload transaksi penjualan kasir."""

    items: list[ItemPesananInput] = Field(..., min_length=1)
    metode: Literal["tunai", "qris"] = "tunai"
    bayar: int = Field(default=0, ge=0, le=500_000_000)
    draft_id: str | None = None


class JualResponse(BaseModel):
    """Respons transaksi penjualan yang tercatat di kp_jual."""

    id: str
    tgl: str
    ts: int
    waktu: str
    items: list[ItemPesananTersimpan]
    itemLabel: str
    total: int
    bayar: int
    kembalian: int
    metode: str
    pencatat: str


class JualUpdateRequest(BaseModel):
    """Payload edit transaksi penjualan oleh admin di halaman Laporan."""

    itemLabel: str | None = Field(default=None, min_length=1, max_length=200)
    total: int | None = Field(default=None, gt=0, le=500_000_000)
    bayar: int | None = Field(default=None, ge=0, le=500_000_000)
    metode: Literal["tunai", "qris", "tunai-manual", "qris-manual"] | None = None
    tgl: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
