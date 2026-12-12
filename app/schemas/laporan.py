# Skema Pydantic v2 untuk ringkasan Laporan, Laba Rugi, Menu Terlaris, dan Grafik.
# Dipanggil oleh app/routers/laporan.py dan app/services/laporan_service.py.

from __future__ import annotations

from pydantic import BaseModel

from app.schemas.beli import BeliItemResponse
from app.schemas.hutang_piutang import RingkasanHutangPiutangResponse
from app.schemas.kasir import ItemPesananTersimpan
from app.schemas.rekap import RekapItemResponse


class JualLaporanItem(BaseModel):
    """Satu transaksi penjualan dengan jam WIB terhitung untuk grafik Jam Sibuk."""

    id: str
    tgl: str
    ts: int
    waktu: str
    jam_wib: int
    items: list[ItemPesananTersimpan]
    itemLabel: str
    total: int
    bayar: int
    kembalian: int
    metode: str
    pencatat: str


class MenuTerlarisItem(BaseModel):
    """Satu peringkat menu terlaris berdasarkan jumlah terjual pada periode."""

    nama: str
    ikon: str
    qty: int
    omset: int


class RingkasanLaporanResponse(BaseModel):
    """Angka ringkasan dan komponen Laba Rugi pada periode terpilih."""

    dari: str
    sampai: str
    jumlah_transaksi: int
    tunai_pos: int
    qris_pos: int
    penyesuaian_cash_rekap: int
    penyesuaian_qris_rekap: int
    total_cash: int
    total_qris: int
    omset_kotor: int
    pengeluaran_per_kategori: dict[str, int]
    total_pengeluaran: int
    laba_operasi: int
    modal_mati: int
    laba_bersih: int
    modal_sudah_kembali: bool


class LaporanLengkapResponse(BaseModel):
    """Payload lengkap halaman Laporan (ringkasan, grafik, riwayat, & hutang/piutang berjalan)."""

    ringkasan: RingkasanLaporanResponse
    menu_terlaris: list[MenuTerlarisItem]
    jam_sibuk_omset: list[int]
    ringkasan_hp: RingkasanHutangPiutangResponse
    juals: list[JualLaporanItem]
    rekaps: list[RekapItemResponse]
    belis: list[BeliItemResponse]
