# Skema validasi login PIN kasir dan identitas sesi pengguna.
# Dipanggil oleh app/routers/auth.py dan app/services/auth_service.py.

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.users import UserPublik


class KasirPilihan(BaseModel):
    """Data minimal kasir untuk dropdown/tombol pilih nama di halaman login."""

    id: str
    nama: str


class PinLoginRequest(BaseModel):
    """Payload login PIN kasir 4 digit."""

    user_id: str = Field(..., min_length=1, max_length=120)
    pin: str = Field(..., pattern=r"^\d{4}$", description="PIN wajib 4 digit angka")


class PinLoginResponse(BaseModel):
    """Respons sukses login PIN berisi Firebase Custom Token untuk signInWithCustomToken."""

    custom_token: str
    user: UserPublik


class SessionUser(BaseModel):
    """Identitas pengguna hasil verifikasi Firebase ID Token di backend."""

    uid: str
    role: Literal["admin", "kasir"]
    nama: str
    user_id: str | None = None
    email: str | None = None
