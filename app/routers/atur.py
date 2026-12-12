# Router API pengaturan warung (kp_app/profil): khusus role admin.
# Dipanggil oleh static/js/atur.js dan tests/test_atur.py.

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.schemas.atur import ProfilWarungSchema
from app.schemas.auth import SessionUser
from app.services.atur_service import AturService, get_atur_service
from app.services.auth_service import require_admin

router = APIRouter(prefix="/api/atur", tags=["atur"])


@router.get("/profil", response_model=ProfilWarungSchema)
def get_profil_warung(
    _admin: SessionUser = Depends(require_admin),
    svc: AturService = Depends(get_atur_service),
) -> ProfilWarungSchema:
    """Ambil profil warung & pengaturan struk (khusus admin)."""
    return svc.get_profil()


@router.put("/profil", response_model=ProfilWarungSchema)
def update_profil_warung(
    payload: ProfilWarungSchema,
    _admin: SessionUser = Depends(require_admin),
    svc: AturService = Depends(get_atur_service),
) -> ProfilWarungSchema:
    """Simpan perubahan profil warung, modal mati, & layout struk (khusus admin)."""
    return svc.simpan_profil(payload)
