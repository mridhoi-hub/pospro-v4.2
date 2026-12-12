# Skema Pydantic v2 untuk tutup kasir / rekap harian unik per tanggal (kp_rekap).
# Dipanggil oleh app/routers/rekap.py dan app/services/rekap_service.py.

from __future__ import annotations

from pydantic import BaseModel, Field


class RekapSimpanRequest(BaseModel):
    """Payload simpan atau perbarui rekap tutup kasir pada tanggal WIB tertentu."""

    tgl: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    ket: str = Field(default="Tutup kasir", max_length=120)
    uang_fisik_laci: int = Field(..., ge=0, le=500_000_000)
    total_qris_livin: int = Field(..., ge=0, le=500_000_000)


class RekapUpdateRequest(BaseModel):
    """Payload edit rekap oleh admin."""

    tgl: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    ket: str | None = Field(default=None, max_length=120)
    uang_fisik_laci: int | None = Field(default=None, ge=0, le=500_000_000)
    total_qris_livin: int | None = Field(default=None, ge=0, le=500_000_000)


class RekapKalkulasiResponse(BaseModel):
    """Preview kalkulasi tutup kasir berdasarkan transaksi app, cicilan, laci, & Livin."""

    tgl: str
    tunai_tercatat_app: int
    cicilan_piutang_tunai: int
    cicilan_hutang_tunai_laci: int
    kas_tunai_diharapkan: int
    uang_fisik_laci: int
    selisih_kas: int
    qris_tercatat_app: int
    cicilan_piutang_qris: int
    qris_transaksi_count: int
    total_qris_livin: int
    selisih_qris: int
    omset_kotor: int


class RekapItemResponse(RekapKalkulasiResponse):
    """Record rekap yang tersimpan di koleksi kp_rekap."""

    id: str
    ts: int
    ket: str
    pencatat: str = ""
    diperbarui: bool = False
