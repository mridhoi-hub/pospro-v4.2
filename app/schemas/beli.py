# Skema Pydantic v2 untuk pengeluaran (koleksi kp_beli).
# Dipanggil oleh app/routers/beli.py dan app/services/beli_service.py.

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

KategoriBeli = Literal["Bahan Baku", "Operasional", "Peralatan", "Lainnya"]


class BeliItemInput(BaseModel):
    """Satu baris pengeluaran pada formulir multi-baris Beli."""

    ket: str = Field(..., min_length=1, max_length=100)
    kat: KategoriBeli = "Bahan Baku"
    nominal: int = Field(..., gt=0, le=500_000_000)
    # Hook opsi hutang di Beli (diaktifkan penuh di Tahap 5)
    is_hutang: bool = False
    nama_pihak: str | None = Field(default=None, max_length=80)
    jatuh_tempo: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class BeliBatchCreateRequest(BaseModel):
    """Payload simpan beberapa baris pengeluaran pada satu tanggal WIB."""

    tgl: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    items: list[BeliItemInput] = Field(..., min_length=1)


class BeliUpdateRequest(BaseModel):
    """Payload edit pengeluaran oleh admin."""

    tgl: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    ket: str | None = Field(default=None, min_length=1, max_length=100)
    kat: KategoriBeli | None = None
    nominal: int | None = Field(default=None, gt=0, le=500_000_000)


class BeliItemResponse(BaseModel):
    """Respons record pengeluaran; ringkasan harian terisi pada daftar riwayat."""

    id: str
    tgl: str
    ts: int
    ket: str
    kat: str
    nominal: int
    is_hutang: bool = False
    hutang_id: str | None = None
    pencatat: str = ""
    total_harian: int | None = None
    jumlah_harian: int | None = None
