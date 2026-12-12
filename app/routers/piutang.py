# Router API Piutang / kasbon pelanggan (kp_piutang), kasbon dari kasir, cicilan, dan CSV.
# Dipanggil oleh static/js/hutang.js, static/js/cart.js, dan tests/test_hutang_piutang.py.

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response

from app.schemas.auth import SessionUser
from app.schemas.common import PesanResponse
from app.schemas.hutang_piutang import (
    CicilanPiutangRequest,
    HutangPiutangResponse,
    HutangPiutangUpdateRequest,
    KasbonKasirRequest,
    PiutangCreateRequest,
)
from app.services.auth_service import require_admin, require_staff
from app.services.hutang_piutang import (
    HutangPiutangService,
    get_hutang_piutang_service,
)

router = APIRouter(prefix="/api/piutang", tags=["piutang"])


@router.get("/export")
def export_piutang_csv(
    _staff: SessionUser = Depends(require_staff),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> Response:
    """Ekspor daftar piutang/kasbon ke format CSV."""
    isi = svc.export_csv("piutang")
    return Response(
        content=isi,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="pospro_piutang.csv"'},
    )


@router.get("", response_model=list[HutangPiutangResponse])
def list_piutang(
    status_filter: str = Query(default="", alias="status"),
    q: str = Query(default=""),
    _staff: SessionUser = Depends(require_staff),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> list[HutangPiutangResponse]:
    """Ambil daftar piutang pelanggan dengan filter status & kata kunci."""
    return svc.list_piutang(status_filter=status_filter, q=q)


@router.post("", response_model=HutangPiutangResponse, status_code=status.HTTP_201_CREATED)
def create_piutang(
    payload: PiutangCreateRequest,
    staff: SessionUser = Depends(require_staff),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> HutangPiutangResponse:
    """Catat piutang baru dari tab Piutang."""
    return svc.buat_piutang(payload, staff)


@router.post("/kasbon", response_model=HutangPiutangResponse, status_code=status.HTTP_201_CREATED)
def create_kasbon_kasir(
    payload: KasbonKasirRequest,
    staff: SessionUser = Depends(require_staff),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> HutangPiutangResponse:
    """Catat kasbon dari keranjang Kasir (nominal dihitung di server, tidak masuk kp_jual)."""
    return svc.buat_kasbon_kasir(payload, staff)


@router.post("/{piutang_id}/cicilan", response_model=HutangPiutangResponse)
def terima_cicilan_piutang(
    piutang_id: str,
    payload: CicilanPiutangRequest,
    staff: SessionUser = Depends(require_staff),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> HutangPiutangResponse:
    """Terima cicilan pembayaran kasbon dari pelanggan."""
    return svc.catat_cicilan_piutang(piutang_id, payload, staff)


@router.patch("/{piutang_id}", response_model=HutangPiutangResponse)
def update_piutang(
    piutang_id: str,
    payload: HutangPiutangUpdateRequest,
    _admin: SessionUser = Depends(require_admin),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> HutangPiutangResponse:
    """Edit catatan piutang (khusus admin)."""
    return svc.update_piutang(piutang_id, payload)


@router.delete("/{piutang_id}", response_model=PesanResponse)
def delete_piutang(
    piutang_id: str,
    _admin: SessionUser = Depends(require_admin),
    svc: HutangPiutangService = Depends(get_hutang_piutang_service),
) -> PesanResponse:
    """Hapus catatan piutang (khusus admin)."""
    svc.delete_piutang(piutang_id)
    return PesanResponse(pesan="Catatan piutang berhasil dihapus")
