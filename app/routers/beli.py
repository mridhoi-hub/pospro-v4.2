# Router API pengeluaran (kp_beli): catat multi-baris untuk staff, edit/hapus khusus admin.
# Dipanggil oleh static/js/beli.js dan tests/test_rekap_beli.py.

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.schemas.auth import SessionUser
from app.schemas.beli import (
    BeliBatchCreateRequest,
    BeliItemResponse,
    BeliUpdateRequest,
)
from app.schemas.common import PesanResponse
from app.services.auth_service import require_admin, require_staff
from app.services.beli_service import BeliService
from app.services.hutang_piutang import get_hutang_piutang_service

router = APIRouter(prefix="/api/beli", tags=["beli"])


def get_beli_service() -> BeliService:
    """Dependency factory dengan hook pembuat dokumen kp_hutang."""
    hp_svc = get_hutang_piutang_service()
    return BeliService(hutang_creator=hp_svc.buat_hutang_dari_beli)


@router.get("", response_model=list[BeliItemResponse])
def list_beli(
    _staff: SessionUser = Depends(require_staff),
    beli_service: BeliService = Depends(get_beli_service),
) -> list[BeliItemResponse]:
    """Ambil riwayat pengeluaran terbaru."""
    return beli_service.list_beli()


@router.post("", response_model=list[BeliItemResponse], status_code=status.HTTP_201_CREATED)
def simpan_batch_beli(
    payload: BeliBatchCreateRequest,
    staff: SessionUser = Depends(require_staff),
    beli_service: BeliService = Depends(get_beli_service),
) -> list[BeliItemResponse]:
    """Simpan satu atau banyak baris pengeluaran sekaligus."""
    return beli_service.simpan_batch(payload, staff)


@router.patch("/{beli_id}", response_model=BeliItemResponse)
def update_beli(
    beli_id: str,
    payload: BeliUpdateRequest,
    _admin: SessionUser = Depends(require_admin),
    beli_service: BeliService = Depends(get_beli_service),
) -> BeliItemResponse:
    """Edit pengeluaran (khusus admin)."""
    return beli_service.update_beli(beli_id, payload)


@router.delete("/{beli_id}", response_model=PesanResponse)
def delete_beli(
    beli_id: str,
    _admin: SessionUser = Depends(require_admin),
    beli_service: BeliService = Depends(get_beli_service),
) -> PesanResponse:
    """Hapus pengeluaran (khusus admin)."""
    beli_service.delete_beli(beli_id)
    return PesanResponse(pesan="Pengeluaran berhasil dihapus")
