# Router API Hutang supplier (kp_hutang), ringkasan berjalan, cicilan, dan ekspor CSV.
# Dipanggil oleh static/js/hutang.js, static/js/report.js, dan tests/test_hutang_piutang.py.

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response

from app.schemas.auth import SessionUser
from app.schemas.common import PesanResponse
from app.schemas.hutang_piutang import (
    CicilanHutangRequest,
    HutangCreateRequest,
    HutangPiutangResponse,
    HutangPiutangUpdateRequest,
    RingkasanHutangPiutangResponse,
)
from app.services.auth_service import require_admin, require_staff
from app.services.hutang_piutang import (
    HutangPiutangService,
    get_hutang_piutang_service,
)

router = APIRouter(prefix="/api/hutang", tags=["hutang"])


@router.get("/ringkasan", response_model=RingkasanHutangPiutangResponse)
def ringkasan_hutang_piutang(
    _staff: SessionUser = Depends(require_staff),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> RingkasanHutangPiutangResponse:
    """Ambil total Piutang Berjalan & Hutang Berjalan (tidak termasuk yang lunas)."""
    return svc.ringkasan_berjalan()


@router.get("/export")
def export_hutang_csv(
    _staff: SessionUser = Depends(require_staff),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> Response:
    """Ekspor daftar hutang ke format CSV."""
    isi = svc.export_csv("hutang")
    return Response(
        content=isi,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="pospro_hutang.csv"'},
    )


@router.get("", response_model=list[HutangPiutangResponse])
def list_hutang(
    status_filter: str = Query(default="", alias="status"),
    q: str = Query(default=""),
    _staff: SessionUser = Depends(require_staff),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> list[HutangPiutangResponse]:
    """Ambil daftar hutang supplier dengan filter status & kata kunci."""
    return svc.list_hutang(status_filter=status_filter, q=q)


@router.post("", response_model=HutangPiutangResponse, status_code=status.HTTP_201_CREATED)
def create_hutang(
    payload: HutangCreateRequest,
    staff: SessionUser = Depends(require_staff),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> HutangPiutangResponse:
    """Catat hutang baru ke supplier."""
    return svc.buat_hutang(payload, staff)


@router.post("/{hutang_id}/cicilan", response_model=HutangPiutangResponse)
def bayar_cicilan_hutang(
    hutang_id: str,
    payload: CicilanHutangRequest,
    staff: SessionUser = Depends(require_staff),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> HutangPiutangResponse:
    """Bayar sebagian atau melunasi hutang ke supplier."""
    return svc.catat_cicilan_hutang(hutang_id, payload, staff)


@router.patch("/{hutang_id}", response_model=HutangPiutangResponse)
def update_hutang(
    hutang_id: str,
    payload: HutangPiutangUpdateRequest,
    _admin: SessionUser = Depends(require_admin),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> HutangPiutangResponse:
    """Edit catatan hutang (khusus admin)."""
    return svc.update_hutang(hutang_id, payload)


@router.delete("/{hutang_id}", response_model=PesanResponse)
def delete_hutang(
    hutang_id: str,
    _admin: SessionUser = Depends(require_admin),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> PesanResponse:
    """Hapus catatan hutang (khusus admin)."""
    svc.delete_hutang(hutang_id)
    return PesanResponse(pesan="Catatan hutang berhasil dihapus")
