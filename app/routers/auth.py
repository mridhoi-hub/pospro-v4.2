# Router autentikasi untuk login PIN kasir, daftar kasir aktif, dan cek sesi token.
# Dipanggil oleh browser (auth.js & login_page.js) serta tests.

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.schemas.auth import (
    KasirPilihan,
    PinLoginRequest,
    PinLoginResponse,
    SessionUser,
)
from app.services.auth_service import AuthService, get_auth_service, get_current_user
from app.services.users_service import UsersService

router = APIRouter(prefix="/auth", tags=["auth"])


def get_users_service() -> UsersService:
    """Dependency factory agar mudah di-override pada pytest."""
    return UsersService()


@router.get("/kasir-options", response_model=list[KasirPilihan])
def daftar_kasir_login(
    users_service: UsersService = Depends(get_users_service),
) -> list[KasirPilihan]:
    """Kembalikan id dan nama kasir aktif saja untuk layar PIN pad (tanpa PIN/hash)."""
    return users_service.list_kasir_aktif_pilihan()


@router.post("/pin", response_model=PinLoginResponse)
def login_dengan_pin(
    payload: PinLoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> PinLoginResponse:
    """Verifikasi PIN kasir 4 digit dan kembalikan Firebase Custom Token."""
    return auth_service.login_kasir_pin(payload.user_id, payload.pin)


@router.get("/me", response_model=SessionUser)
def profil_sesi_saat_ini(
    user: SessionUser = Depends(get_current_user),
) -> SessionUser:
    """Kembalikan identitas & role pengguna dari Firebase ID Token aktif."""
    return user
