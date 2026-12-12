# Layanan Laporan penjualan, Laba Rugi, 5 grafik analytics, dan ekspor CSV POSPro v4.
# Dipanggil oleh app/routers/laporan.py; rumus laba didelegasikan ke finance.py.

from __future__ import annotations

from typing import Literal

from app.repositories.app_repo import AppRepo
from app.repositories.beli_repo import BeliRepo
from app.repositories.jual_repo import JualRepo
from app.repositories.rekap_repo import RekapRepo
from app.schemas.beli import BeliItemResponse
from app.schemas.laporan import (
    JualLaporanItem,
    LaporanLengkapResponse,
    RingkasanLaporanResponse,
)
from app.schemas.rekap import RekapItemResponse
from app.services.beli_service import _ke_beli_response
from app.services.finance import hitung_laba
from app.services.hutang_piutang import (
    HutangPiutangService,
    get_hutang_piutang_service,
)
from app.services.laporan_utils import (
    KATEGORI_PENGELUARAN,
    buat_csv_laporan,
    ekstrak_tgl_dan_jam_wib,
    hitung_top_menu,
    ke_jual_laporan_item,
    tentukan_rentang_periode,
)
from app.services.rekap_service import _ke_rekap_response


class LaporanService:
    """Agregasi data kp_jual, kp_rekap, kp_beli, modal mati, dan hutang/piutang berjalan."""

    def __init__(
        self,
        jual_repo: JualRepo | None = None,
        beli_repo: BeliRepo | None = None,
        rekap_repo: RekapRepo | None = None,
        app_repo: AppRepo | None = None,
        hp_service: HutangPiutangService | None = None,
    ) -> None:
        self._jual_repo = jual_repo or JualRepo()
        self._beli_repo = beli_repo or BeliRepo()
        self._rekap_repo = rekap_repo or RekapRepo()
        self._app_repo = app_repo or AppRepo()
        self._hp_service = hp_service or get_hutang_piutang_service()

    def _kumpulkan_data_periode(
        self, dari: str, sampai: str
    ) -> tuple[list[JualLaporanItem], list[RekapItemResponse], list[BeliItemResponse]]:
        juals: list[JualLaporanItem] = []
        for doc in self._jual_repo.list_jual():
            tgl, jam_wib = ekstrak_tgl_dan_jam_wib(doc)
            if dari <= tgl <= sampai:
                juals.append(ke_jual_laporan_item(doc, tgl, jam_wib))

        rekaps: list[RekapItemResponse] = []
        for d in self._rekap_repo.list_rekap():
            r = _ke_rekap_response(d)
            if r.tgl and dari <= r.tgl <= sampai:
                rekaps.append(r)

        belis: list[BeliItemResponse] = []
        for d in self._beli_repo.list_beli():
            tgl_beli = str(d.get("tgl") or d.get("tanggal") or d.get("beliTgl") or "").strip()
            doc_norm = dict(d, tgl=tgl_beli)
            b = _ke_beli_response(doc_norm)
            if b.tgl and dari <= b.tgl <= sampai:
                belis.append(b)
        return juals, rekaps, belis

    def _agregasi_pendapatan(
        self, juals: list[JualLaporanItem], rekaps: list[RekapItemResponse]
    ) -> tuple[int, int, int, int]:
        tunai_by_tgl: dict[str, int] = {}
        qris_by_tgl: dict[str, int] = {}
        for j in juals:
            target = qris_by_tgl if j.metode in ("qris", "qris-manual") else tunai_by_tgl
            target[j.tgl] = target.get(j.tgl, 0) + j.total

        rekap_by_tgl = {r.tgl: r for r in rekaps}
        total_cash = 0
        total_qris = 0
        # Gunakan angka tutup kasir (laci + Livin) untuk hari yang sudah direkap agar tidak dobel hitung.
        for tgl in set(tunai_by_tgl) | set(qris_by_tgl) | set(rekap_by_tgl):
            if tgl in rekap_by_tgl:
                total_cash += rekap_by_tgl[tgl].uang_fisik_laci
                total_qris += rekap_by_tgl[tgl].total_qris_livin
            else:
                total_cash += tunai_by_tgl.get(tgl, 0)
                total_qris += qris_by_tgl.get(tgl, 0)
        return sum(tunai_by_tgl.values()), sum(qris_by_tgl.values()), total_cash, total_qris

    def _hitung_ringkasan(
        self,
        dari: str,
        sampai: str,
        juals: list[JualLaporanItem],
        rekaps: list[RekapItemResponse],
        belis: list[BeliItemResponse],
    ) -> RingkasanLaporanResponse:
        tunai_pos, qris_pos, total_cash, total_qris = self._agregasi_pendapatan(juals, rekaps)
        omset_kotor = total_cash + total_qris

        per_kat: dict[str, int] = {k: 0 for k in KATEGORI_PENGELUARAN}
        for b in belis:
            per_kat[b.kat] = per_kat.get(b.kat, 0) + b.nominal
        total_pengeluaran = sum(b.nominal for b in belis)

        profil = self._app_repo.get_setting("profil") or {}
        modal_mati = int(profil.get("modal", 0) or 0)
        laba = hitung_laba(omset_kotor, total_pengeluaran, modal_mati)

        return RingkasanLaporanResponse(
            dari=dari,
            sampai=sampai,
            jumlah_transaksi=len(juals),
            tunai_pos=tunai_pos,
            qris_pos=qris_pos,
            penyesuaian_cash_rekap=total_cash - tunai_pos,
            penyesuaian_qris_rekap=total_qris - qris_pos,
            total_cash=total_cash,
            total_qris=total_qris,
            omset_kotor=omset_kotor,
            pengeluaran_per_kategori=per_kat,
            total_pengeluaran=total_pengeluaran,
            laba_operasi=laba.laba_operasi,
            modal_mati=modal_mati,
            laba_bersih=laba.laba_bersih,
            modal_sudah_kembali=laba.laba_operasi >= modal_mati,
        )

    def ambil_laporan(
        self, periode: str = "hari", dari: str = "", sampai: str = ""
    ) -> LaporanLengkapResponse:
        """Susun payload lengkap laporan, Laba Rugi, 5 grafik, riwayat, & hutang berjalan."""
        tgl_dari, tgl_sampai = tentukan_rentang_periode(periode, dari, sampai)
        juals, rekaps, belis = self._kumpulkan_data_periode(tgl_dari, tgl_sampai)
        ringkasan = self._hitung_ringkasan(tgl_dari, tgl_sampai, juals, rekaps, belis)

        jam_sibuk = [0] * 24
        for j in juals:
            jam_sibuk[j.jam_wib] += j.total

        return LaporanLengkapResponse(
            ringkasan=ringkasan,
            menu_terlaris=hitung_top_menu(juals, limit=10),
            jam_sibuk_omset=jam_sibuk,
            ringkasan_hp=self._hp_service.ringkasan_berjalan(),
            juals=juals,
            rekaps=rekaps,
            belis=belis,
        )

    def export_csv(
        self,
        jenis: Literal["jual", "beli"],
        periode: str = "hari",
        dari: str = "",
        sampai: str = "",
    ) -> tuple[str, str]:
        """Hasilkan (isi_csv, nama_file) sesuai periode terpilih."""
        tgl_dari, tgl_sampai = tentukan_rentang_periode(periode, dari, sampai)
        juals, rekaps, belis = self._kumpulkan_data_periode(tgl_dari, tgl_sampai)
        isi = buat_csv_laporan(jenis, juals, rekaps, belis)
        prefix = "penjualan" if jenis == "jual" else "pengeluaran"
        return isi, f"{prefix}_{tgl_dari}_{tgl_sampai}.csv"


def get_laporan_service() -> LaporanService:
    """Dependency factory agar mudah di-override pada pytest."""
    return LaporanService()
