# Skema respons umum untuk pesan status dan error terstruktur.
# Dipanggil oleh seluruh router API dan exception handler main.py.

from __future__ import annotations

from pydantic import BaseModel


class PesanResponse(BaseModel):
    """Respons standar berisi pesan singkat."""

    ok: bool = True
    pesan: str


class ErrorResponse(BaseModel):
    """Respons error seragam untuk memudahkan pelacakan bug."""

    detail: str
    sumber: str
