# Router manajemen kasir (koleksi kp_users), khusus role admin.
# Dipanggil oleh halaman users.html lewat static/js/users.js.

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.auth import SessionUser
from app.schemas.common import PesanResponse
from app.schemas.users import UserCreateRequest, UserPublik, UserUpdateRequest
from app.services.auth_service import require_admin
from app.services.users_service import UsersService

router = APIRouter(prefix="/api/users", tags=["users"])


def get_users_service() -> UsersService:
    """Dependency factory agar mudah di-override pada pytest."""
    return UsersService()


@router.get("", response_model=list[UserPublik])
def list_users(
    _admin: SessionUser = Depends(require_admin),
    users_service: UsersService = Depends(get_users_service),
) -> list[UserPublik]:
    """Ambil daftar kasir untuk admin (aman mengembalikan [] bila kosong)."""
    return users_service.list_kasir_publik()


@router.post("", response_model=UserPublik, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    _admin: SessionUser = Depends(require_admin),
    users_service: UsersService = Depends(get_users_service),
) -> UserPublik:
    """Tambah kasir baru dengan PIN 4 digit yang di-hash bcrypt di server."""
    try:
        return users_service.create_kasir(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/{user_id}", response_model=UserPublik)
def update_user(
    user_id: str,
    payload: UserUpdateRequest,
    _admin: SessionUser = Depends(require_admin),
    users_service: UsersService = Depends(get_users_service),
) -> UserPublik:
    """Ubah data kasir, ganti PIN, aktif/nonaktif, atau buka kunci lockout."""
    try:
        updated = users_service.update_kasir(user_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="[users.update_user] Kasir tidak ditemukan")
    return updated


@router.delete("/{user_id}", response_model=PesanResponse)
def delete_user(
    user_id: str,
    _admin: SessionUser = Depends(require_admin),
    users_service: UsersService = Depends(get_users_service),
) -> PesanResponse:
    """Hapus akun kasir berdasarkan ID."""
    berhasil = users_service.delete_kasir(user_id)
    if not berhasil:
        raise HTTPException(status_code=404, detail="[users.delete_user] Kasir tidak ditemukan")
    return PesanResponse(pesan="Kasir berhasil dihapus")
