# Skema Pydantic v2 untuk kalkulator manual dan generator QRIS dinamis.
# Dipanggil oleh app/routers/manual.py.

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ManualItemInput(BaseModel):
    """Satu baris item pada kalkulator manual (angka_layar * 1000 = Rupiah)."""

    keterangan: str = Field(default="Item Manual", max_length=60)
    angka_layar: str = Field(..., min_length=1, max_length=16)


class ManualJualRequest(BaseModel):
    """Payload checkout transaksi manual (tunai-manual atau qris-manual)."""

    items: list[ManualItemInput] = Field(..., min_length=1)
    metode: Literal["tunai-manual", "qris-manual"] = "tunai-manual"
    bayar: int = Field(default=0, ge=0, le=500_000_000)


class QrisGenerateRequest(BaseModel):
    """Payload permintaan string QRIS dinamis."""

    nominal: int = Field(..., gt=0, le=500_000_000)


class QrisGenerateResponse(BaseModel):
    """Respons string QRIS dinamis siap dirender ke QR code."""

    nominal: int
    qris_string: str
