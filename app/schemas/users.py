# Skema validasi manajemen kasir (koleksi kp_users).
# Dipanggil oleh app/routers/users.py, app/services/users_service.py, dan auth.py.

from __future__ import annotations

from pydantic import BaseModel, Field


class UserPublik(BaseModel):
    """Representasi kasir yang aman dikirim ke browser (tanpa pin_hash)."""

    id: str
    nama: str
    aktif: bool = True
    gagal_pin: int = 0
    terkunci_sampai_ts: int | None = None
    dibuat_tgl: str = ""
    dibuat_ts: int = 0


class UserCreateRequest(BaseModel):
    """Payload tambah kasir baru oleh admin."""

    nama: str = Field(..., min_length=1, max_length=60)
    pin: str = Field(..., pattern=r"^\d{4}$", description="PIN wajib 4 digit angka")
    aktif: bool = True


class UserUpdateRequest(BaseModel):
    """Payload ubah data kasir, reset PIN, atau buka kunci lockout."""

    nama: str | None = Field(default=None, min_length=1, max_length=60)
    pin: str | None = Field(default=None, pattern=r"^\d{4}$")
    aktif: bool | None = None
    reset_kunci: bool = False
