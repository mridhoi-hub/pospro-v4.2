# Layanan preview dan simpan Rekap Tutup Kasir unik per tanggal (kp_rekap).
# Dipanggil oleh app/routers/rekap.py; seluruh rumus uang didelegasikan ke finance.py.

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from app.config import timestamp_detik_sekarang
from app.repositories.jual_repo import JualRepo
from app.repositories.rekap_repo import RekapRepo
from app.schemas.auth import SessionUser
from app.schemas.rekap import (
    RekapItemResponse,
    RekapKalkulasiResponse,
    RekapSimpanRequest,
    RekapUpdateRequest,
)
from app.services.finance import hitung_ringkasan_rekap


def _ambil_tgl_jual(doc: dict[str, Any]) -> str:
    """Ambil tgl YYYY-MM-DD dari field tgl atau fallback waktu DD/MM/YYYY data lama."""
    tgl = str(doc.get("tgl", "")).strip()
    if len(tgl) == 10 and tgl[4] == "-":
        return tgl
    waktu = str(doc.get("waktu", ""))
    bagian_tgl = waktu.split(",")[0].split(" ")[0].strip()
    parts = bagian_tgl.split("/")
    if len(parts) == 3:
        hari, bulan, tahun = parts
        return f"{tahun}-{bulan.zfill(2)}-{hari.zfill(2)}"
    return ""


def _ke_rekap_response(doc: dict[str, Any], diperbarui: bool = False) -> RekapItemResponse:
    tgl_val = str(doc.get("tgl") or doc.get("rekapTgl") or "").strip()
    ket_raw = doc.get("ket") if doc.get("ket") not in (None, "") else doc.get("rekapKet")
    ket_val = str(ket_raw).strip() if ket_raw and str(ket_raw).strip() else "Tutup kasir"
    fisik_val = doc.get("uang_fisik_laci")
    if fisik_val is None:
        fisik_val = doc.get("fisik", doc.get("rekapFisik", 0))
    livin_val = doc.get("total_qris_livin")
    if livin_val is None:
        livin_val = doc.get("totalQris", doc.get("qrisLuar", 0))
    omset_val = doc.get("omset_kotor")
    if omset_val is None:
        omset_val = doc.get("omsetKotor", doc.get("lapTotJual", 0))
    selisih_qris_val = doc.get("selisih_qris")
    if selisih_qris_val is None:
        selisih_qris_val = doc.get("selisihQris", 0)

    return RekapItemResponse(
        id=str(doc.get("id", "")),
        tgl=tgl_val,
        ts=int(doc.get("ts", 0) or 0),
        ket=ket_val,
        uang_fisik_laci=int(fisik_val or 0),
        total_qris_livin=int(livin_val or 0),
        tunai_tercatat_app=int(doc.get("tunai_tercatat_app", doc.get("tunaiApp", 0)) or 0),
        qris_tercatat_app=int(doc.get("qris_tercatat_app", doc.get("qrisApp", 0)) or 0),
        cicilan_piutang_tunai=int(doc.get("cicilan_piutang_tunai", 0) or 0),
        cicilan_hutang_tunai_laci=int(doc.get("cicilan_hutang_tunai_laci", 0) or 0),
        cicilan_piutang_qris=int(doc.get("cicilan_piutang_qris", 0) or 0),
        qris_transaksi_count=int(doc.get("qris_transaksi_count", 0) or 0),
        kas_tunai_diharapkan=int(doc.get("kas_tunai_diharapkan", 0) or 0),
        selisih_kas=int(doc.get("selisih_kas", doc.get("selisih", 0)) or 0),
        selisih_qris=int(selisih_qris_val or 0),
        omset_kotor=int(omset_val or 0),
        pencatat=str(doc.get("pencatat", "")),
        diperbarui=diperbarui,
    )


class RekapService:
    """Logika tutup kasir harian yang unik per tanggal WIB."""

    def __init__(
        self,
        rekap_repo: RekapRepo | None = None,
        jual_repo: JualRepo | None = None,
        cicilan_provider: Any | None = None,
    ) -> None:
        self._rekap_repo = rekap_repo or RekapRepo()
        self._jual_repo = jual_repo or JualRepo()
        # Hook untuk Tahap 5: mengambil total cicilan hutang/piutang pada tanggal tgl
        self._cicilan_provider = cicilan_provider

    def _agregasi_jual_harian(self, tgl: str) -> tuple[int, int, int]:
        tunai_app = 0
        qris_app = 0
        qris_count = 0
        for doc in self._jual_repo.list_jual():
            if _ambil_tgl_jual(doc) != tgl:
                continue
            metode = str(doc.get("metode", "tunai"))
            total = int(doc.get("total", 0) or 0)
            if metode in ("qris", "qris-manual"):
                qris_app += total
                qris_count += 1
            else:
                tunai_app += total
        return tunai_app, qris_app, qris_count

    def _agregasi_cicilan_harian(self, tgl: str) -> tuple[int, int, int]:
        if self._cicilan_provider is None:
            return 0, 0, 0
        return self._cicilan_provider(tgl)

    def hitung_preview(
        self, tgl: str, uang_fisik_laci: int, total_qris_livin: int
    ) -> RekapKalkulasiResponse:
        """Hitung preview tutup kasir dari transaksi app + cicilan hutang/piutang + laci + Livin."""
        tunai_app, qris_app, qris_count = self._agregasi_jual_harian(tgl)
        piutang_tunai, piutang_qris, hutang_tunai_laci = self._agregasi_cicilan_harian(tgl)

        ringkasan = hitung_ringkasan_rekap(
            uang_fisik_laci=uang_fisik_laci,
            total_qris_livin=total_qris_livin,
            tunai_tercatat_app=tunai_app,
            qris_tercatat_app=qris_app,
            cicilan_piutang_tunai=piutang_tunai,
            cicilan_hutang_tunai_laci=hutang_tunai_laci,
            cicilan_piutang_qris=piutang_qris,
        )
        return RekapKalkulasiResponse(
            tgl=tgl,
            tunai_tercatat_app=tunai_app,
            cicilan_piutang_tunai=piutang_tunai,
            cicilan_hutang_tunai_laci=hutang_tunai_laci,
            kas_tunai_diharapkan=ringkasan.kas_tunai_diharapkan,
            uang_fisik_laci=uang_fisik_laci,
            selisih_kas=ringkasan.selisih_kas,
            qris_tercatat_app=qris_app + piutang_qris,
            cicilan_piutang_qris=piutang_qris,
            qris_transaksi_count=qris_count,
            total_qris_livin=total_qris_livin,
            selisih_qris=ringkasan.selisih_qris,
            omset_kotor=ringkasan.omset_kotor,
        )

    def simpan_rekap(self, payload: RekapSimpanRequest, user: SessionUser) -> RekapItemResponse:
        """Simpan atau update rekap untuk tanggal tgl (mencegah omset ganda)."""
        kalkulasi = self.hitung_preview(
            payload.tgl, payload.uang_fisik_laci, payload.total_qris_livin
        )
        record = kalkulasi.model_dump()
        record.update(
            {
                "ts": timestamp_detik_sekarang(),
                "ket": payload.ket.strip() or "Tutup kasir",
                "pencatat": user.nama,
                "pencatat_uid": user.uid,
            }
        )
        saved, diperbarui = self._rekap_repo.upsert_by_tgl(payload.tgl, record)
        return _ke_rekap_response(saved, diperbarui=diperbarui)

    def list_rekap(self, limit: int = 60) -> list[RekapItemResponse]:
        """Ambil daftar rekap tutup kasir terbaru."""
        return [_ke_rekap_response(d) for d in self._rekap_repo.list_rekap()[:limit]]

    def update_rekap(self, rekap_id: str, payload: RekapUpdateRequest) -> RekapItemResponse:
        """Edit rekap oleh admin dan hitung ulang selisih serta omset kotornya."""
        existing = self._rekap_repo.get_rekap_by_id(rekap_id)
        if existing is None:
            raise HTTPException(status_code=404, detail="[rekap_service.update_rekap] Rekap tidak ditemukan")

        tgl = payload.tgl or str(existing.get("tgl", ""))
        fisik = payload.uang_fisik_laci if payload.uang_fisik_laci is not None else int(existing.get("uang_fisik_laci", 0))
        livin = payload.total_qris_livin if payload.total_qris_livin is not None else int(existing.get("total_qris_livin", 0))
        ket = payload.ket.strip() if payload.ket is not None else str(existing.get("ket", "Tutup kasir"))

        kalkulasi = self.hitung_preview(tgl, fisik, livin)
        fields = kalkulasi.model_dump()
        fields["ket"] = ket
        fields["ts"] = timestamp_detik_sekarang()

        updated = self._rekap_repo.update_rekap(rekap_id, fields)
        if updated is None:
            raise HTTPException(status_code=404, detail="[rekap_service.update_rekap] Rekap tidak ditemukan")
        return _ke_rekap_response(updated, diperbarui=True)

    def delete_rekap(self, rekap_id: str) -> None:
        """Hapus rekap (khusus admin)."""
        if not self._rekap_repo.delete_rekap(rekap_id):
            raise HTTPException(status_code=404, detail="[rekap_service.delete_rekap] Rekap tidak ditemukan")
