# Skema Pydantic v2 untuk modul Hutang (supplier) dan Piutang (kasbon pelanggan).
# Dipanggil oleh app/routers/hutang.py, piutang.py, dan services/hutang_piutang.py.

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.kasir import ItemPesananInput

StatusHutangPiutang = Literal["belum_lunas", "sebagian", "terlambat", "lunas"]
MetodeCicilanHutang = Literal["tunai_laci", "transfer", "qris"]
MetodeCicilanPiutang = Literal["tunai", "qris"]


class PembayaranCicilanItem(BaseModel):
    """Satu entri pembayaran cicilan pada array pembayaran."""

    tanggal: str
    nominal: int
    metode: str
    pencatat: str
    ts: int = 0


class HutangCreateRequest(BaseModel):
    """Payload catat hutang baru ke supplier."""

    nama_pihak: str = Field(..., min_length=1, max_length=80)
    nominal_awal: int = Field(..., gt=0, le=500_000_000)
    tanggal: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    jatuh_tempo: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    keterangan: str = Field(default="", max_length=150)


class PiutangCreateRequest(BaseModel):
    """Payload catat piutang/kasbon baru dari tab Piutang."""

    nama_pihak: str = Field(..., min_length=1, max_length=80)
    nominal_awal: int = Field(..., gt=0, le=500_000_000)
    tanggal: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    jatuh_tempo: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    keterangan: str = Field(default="", max_length=150)


class KasbonKasirRequest(BaseModel):
    """Payload catat kasbon langsung dari keranjang Kasir (dihitung di server dari kp_menu)."""

    nama_pihak: str = Field(..., min_length=1, max_length=80)
    items: list[ItemPesananInput] = Field(..., min_length=1)
    jatuh_tempo: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    keterangan: str = Field(default="", max_length=150)
    draft_id: str | None = None


class CicilanHutangRequest(BaseModel):
    """Payload bayar cicilan hutang ke supplier."""

    nominal: int = Field(..., gt=0, le=500_000_000)
    metode: MetodeCicilanHutang = "tunai_laci"
    tanggal: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class CicilanPiutangRequest(BaseModel):
    """Payload terima cicilan piutang dari pelanggan."""

    nominal: int = Field(..., gt=0, le=500_000_000)
    metode: MetodeCicilanPiutang = "tunai"
    tanggal: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class HutangPiutangUpdateRequest(BaseModel):
    """Payload edit hutang/piutang oleh admin."""

    nama_pihak: str | None = Field(default=None, min_length=1, max_length=80)
    nominal_awal: int | None = Field(default=None, gt=0, le=500_000_000)
    tanggal: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    jatuh_tempo: str | None = Field(default=None, pattern=r"^(\d{4}-\d{2}-\d{2})?$")
    keterangan: str | None = Field(default=None, max_length=150)


class HutangPiutangResponse(BaseModel):
    """Representasi dokumen kp_hutang atau kp_piutang dengan sisa & status terkini."""

    id: str
    nama_pihak: str
    nominal_awal: int
    total_bayar: int
    sisa: int
    status: StatusHutangPiutang
    tanggal: str
    jatuh_tempo: str | None = None
    keterangan: str = ""
    pembayaran: list[PembayaranCicilanItem] = []
    beli_id: str | None = None
    pencatat: str = ""
    ts: int = 0


class RingkasanHutangPiutangResponse(BaseModel):
    """Kartu ringkasan Piutang Berjalan dan Hutang Berjalan (tidak termasuk yang lunas)."""

    piutang_berjalan_total: int
    piutang_berjalan_jumlah: int
    piutang_terlambat_jumlah: int
    hutang_berjalan_total: int
    hutang_berjalan_jumlah: int
    hutang_terlambat_jumlah: int
