# Router API kalkulator manual dan pembangkit QRIS dinamis.
# Dipanggil oleh static/js/calculator.js dan static/js/qris.js.

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.schemas.auth import SessionUser
from app.schemas.kasir import JualResponse
from app.schemas.manual import (
    ManualJualRequest,
    QrisGenerateRequest,
    QrisGenerateResponse,
)
from app.services.auth_service import require_staff
from app.services.manual_service import ManualService
from app.services.qris import buat_qris_dinamis

router = APIRouter(tags=["manual-qris"])


def get_manual_service() -> ManualService:
    """Dependency factory agar mudah di-override pada pytest."""
    return ManualService()


@router.post("/api/manual/jual", response_model=JualResponse, status_code=status.HTTP_201_CREATED)
def buat_jual_manual(
    payload: ManualJualRequest,
    staff: SessionUser = Depends(require_staff),
    manual_service: ManualService = Depends(get_manual_service),
) -> JualResponse:
    """Simpan transaksi kalkulator manual (angka_layar * 1000) ke kp_jual."""
    return manual_service.buat_transaksi_manual(payload, staff)


@router.post("/api/qris/generate", response_model=QrisGenerateResponse)
def generate_qris_dinamis(
    payload: QrisGenerateRequest,
    _staff: SessionUser = Depends(require_staff),
) -> QrisGenerateResponse:
    """Hasilkan string QRIS dinamis dengan Tag 54 nominal dan CRC16 baru."""
    qris_string = buat_qris_dinamis(payload.nominal)
    return QrisGenerateResponse(nominal=payload.nominal, qris_string=qris_string)
