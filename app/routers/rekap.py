# Router API Rekap Tutup Kasir (kp_rekap): preview, upsert unik per tgl, dan edit/hapus admin.
# Dipanggil oleh static/js/tutup.js dan tests/test_rekap_beli.py.

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.config import format_tgl_wib
from app.schemas.auth import SessionUser
from app.schemas.common import PesanResponse
from app.schemas.rekap import (
    RekapItemResponse,
    RekapKalkulasiResponse,
    RekapSimpanRequest,
    RekapUpdateRequest,
)
from app.services.auth_service import require_admin, require_staff
from app.services.hutang_piutang import get_hutang_piutang_service
from app.services.rekap_service import RekapService

router = APIRouter(prefix="/api/rekap", tags=["rekap"])


def get_rekap_service() -> RekapService:
    """Dependency factory dengan agregasi cicilan harian kp_hutang & kp_piutang."""
    hp_svc = get_hutang_piutang_service()
    return RekapService(cicilan_provider=hp_svc.agregasi_cicilan_harian)


@router.get("/preview", response_model=RekapKalkulasiResponse)
def preview_rekap(
    tgl: str = Query(default="", pattern=r"^(\d{4}-\d{2}-\d{2})?$"),
    uang_fisik_laci: int = Query(default=0, ge=0),
    total_qris_livin: int = Query(default=0, ge=0),
    _staff: SessionUser = Depends(require_staff),
    rekap_service: RekapService = Depends(get_rekap_service),
) -> RekapKalkulasiResponse:
    """Hitung preview rekap tutup kasir pada tanggal WIB tertentu."""
    tanggal_target = tgl or format_tgl_wib()
    return rekap_service.hitung_preview(tanggal_target, uang_fisik_laci, total_qris_livin)


@router.get("", response_model=list[RekapItemResponse])
def list_rekap(
    _staff: SessionUser = Depends(require_staff),
    rekap_service: RekapService = Depends(get_rekap_service),
) -> list[RekapItemResponse]:
    """Ambil riwayat rekap tutup kasir."""
    return rekap_service.list_rekap()


@router.post("", response_model=RekapItemResponse)
def simpan_rekap(
    payload: RekapSimpanRequest,
    staff: SessionUser = Depends(require_staff),
    rekap_service: RekapService = Depends(get_rekap_service),
) -> RekapItemResponse:
    """Simpan atau perbarui rekap unik per tanggal (cegah omset ganda)."""
    return rekap_service.simpan_rekap(payload, staff)


@router.patch("/{rekap_id}", response_model=RekapItemResponse)
def update_rekap(
    rekap_id: str,
    payload: RekapUpdateRequest,
    _admin: SessionUser = Depends(require_admin),
    rekap_service: RekapService = Depends(get_rekap_service),
) -> RekapItemResponse:
    """Edit rekap tutup kasir (khusus admin)."""
    return rekap_service.update_rekap(rekap_id, payload)


@router.delete("/{rekap_id}", response_model=PesanResponse)
def delete_rekap(
    rekap_id: str,
    _admin: SessionUser = Depends(require_admin),
    rekap_service: RekapService = Depends(get_rekap_service),
) -> PesanResponse:
    """Hapus rekap tutup kasir (khusus admin)."""
    rekap_service.delete_rekap(rekap_id)
    return PesanResponse(pesan="Rekap berhasil dihapus")
