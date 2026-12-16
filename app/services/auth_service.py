# Layanan autentikasi (Firebase ID Token, PIN Kasir + Lockout, Custom Token, Role Guard).
# Dipanggil oleh app/routers/auth.py dan sebagai dependency guard di seluruh router.

from __future__ import annotations

import logging
from typing import Any, Callable

from firebase_admin import auth as firebase_auth
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings, timestamp_detik_sekarang
from app.repositories.firestore_client import get_firebase_auth
from app.repositories.users_repo import UsersRepo
from app.schemas.auth import PinLoginResponse, SessionUser
from app.services.users_service import ke_user_publik, verifikasi_pin_hash

logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)

# Kebijakan aksi khusus admin vs kasir untuk menjaga pemisahan hak akses di backend
AKSI_KHUSUS_ADMIN = {
    "kelola_users",
    "kelola_atur",
    "edit_hapus_jual",
    "edit_hapus_beli",
    "edit_hapus_rekap",
    "edit_hapus_hutang",
    "edit_hapus_piutang",
}
AKSI_STAFF = {
    "catat_jual",
    "catat_beli",
    "catat_beli_hutang",
    "catat_kasbon",
    "terima_cicilan_piutang",
    "catat_cicilan_hutang",
}


def cek_izin_aksi(user: SessionUser, aksi: str) -> bool:
    """Evaluasi apakah peran pengguna diizinkan menjalankan aksi domain tertentu."""
    if user.role == "admin":
        return aksi in AKSI_KHUSUS_ADMIN or aksi in AKSI_STAFF
    if user.role == "kasir":
        return aksi in AKSI_STAFF
    return False


def _ambil_fb_auth(fb_auth_override: Any | None = None) -> Any:
    return fb_auth_override if fb_auth_override is not None else get_firebase_auth()


class AuthService:
    """Layanan verifikasi PIN kasir, lockout 5x/5m, dan verifikasi Firebase ID token."""

    def __init__(
        self,
        users_repo: UsersRepo | None = None,
        fb_auth: Any | None = None,
        now_ts_fn: Callable[[], int] = timestamp_detik_sekarang,
    ) -> None:
        self._users_repo = users_repo or UsersRepo()
        self._fb_auth = fb_auth
        self._now_ts_fn = now_ts_fn

    def login_kasir_pin(self, user_id: str, pin: str) -> PinLoginResponse:
        """Verifikasi PIN kasir dengan lockout 5x salah -> kunci 5 menit."""
        user_doc = self._users_repo.get_user_by_id(user_id)
        if not user_doc:
            raise HTTPException(status_code=404, detail="[auth_service.login_kasir_pin] Kasir tidak ditemukan")
        if not bool(user_doc.get("aktif", True)):
            raise HTTPException(status_code=403, detail="[auth_service.login_kasir_pin] Akun kasir nonaktif")

        sekarang_ts = self._now_ts_fn()
        terkunci_sampai = user_doc.get("terkunci_sampai_ts")
        if isinstance(terkunci_sampai, (int, float)) and int(terkunci_sampai) > sekarang_ts:
            sisa_detik = int(terkunci_sampai) - sekarang_ts
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=f"Akun kasir terkunci. Coba lagi dalam {sisa_detik} detik.",
            )

        # Jika lockout lama sudah lewat, mulai ulang hitungan gagal dari 0
        gagal_sebelumnya = int(user_doc.get("gagal_pin", 0) or 0)
        if isinstance(terkunci_sampai, (int, float)) and int(terkunci_sampai) <= sekarang_ts:
            gagal_sebelumnya = 0

        if not verifikasi_pin_hash(pin, str(user_doc.get("pin_hash", ""))):
            self._tangani_pin_salah(user_id, gagal_sebelumnya, sekarang_ts)

        if gagal_sebelumnya or terkunci_sampai is not None:
            self._users_repo.simpan_status_pin(user_id, 0, None)
        custom_token = self._buat_custom_token_kasir(user_id, str(user_doc.get("nama", "Kasir")))
        user_doc_bersih = dict(user_doc, gagal_pin=0, terkunci_sampai_ts=None)
        return PinLoginResponse(custom_token=custom_token, user=ke_user_publik(user_doc_bersih))

    def _tangani_pin_salah(self, user_id: str, gagal_sebelumnya: int, sekarang_ts: int) -> None:
        settings = get_settings()
        gagal_baru = gagal_sebelumnya + 1
        if gagal_baru >= settings.pin_max_gagal:
            kunci_sampai = sekarang_ts + settings.pin_kunci_detik
            self._users_repo.simpan_status_pin(user_id, gagal_baru, kunci_sampai)
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail="PIN salah 5 kali. Akun kasir dikunci selama 5 menit.",
            )

        self._users_repo.simpan_status_pin(user_id, gagal_baru, None)
        sisa_coba = settings.pin_max_gagal - gagal_baru
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"PIN salah. Sisa percobaan: {sisa_coba}x.",
        )

    def _buat_custom_token_kasir(self, user_id: str, nama: str) -> str:
        fb_auth = _ambil_fb_auth(self._fb_auth)
        try:
            uid = f"kasir:{user_id}"
            claims = {"role": "kasir", "nama": nama, "user_id": user_id}
            raw_token = fb_auth.create_custom_token(uid, claims)
            return raw_token.decode("utf-8") if isinstance(raw_token, bytes) else str(raw_token)
        except Exception as exc:
            logger.error("[auth_service] Gagal buat custom token kasir %s: %s", user_id, exc)
            raise HTTPException(
                status_code=500,
                detail="[auth_service._buat_custom_token_kasir] Gagal membuat sesi login kasir",
            ) from exc

    def verifikasi_id_token(self, token: str) -> SessionUser:
        """Verifikasi Firebase ID Token dari header Bearer dan baca custom claim role."""
        fb_auth = _ambil_fb_auth(self._fb_auth)
        try:
            decoded = fb_auth.verify_id_token(token)
        except (
            ValueError,
            firebase_auth.InvalidIdTokenError,
            firebase_auth.ExpiredIdTokenError,
            firebase_auth.RevokedIdTokenError,
        ) as exc:
            logger.warning("[auth_service] ID token ditolak (%s)", type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="[auth_service.verifikasi_id_token] Sesi login tidak valid atau kedaluwarsa",
            ) from exc
        except firebase_auth.CertificateFetchError as exc:
            logger.exception("[auth_service] Gagal mengambil sertifikat verifikasi Firebase")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="[auth_service.verifikasi_id_token] Layanan autentikasi sementara tidak tersedia",
            ) from exc
        except Exception as exc:
            logger.exception("[auth_service] Kegagalan tak terduga saat verifikasi ID token")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="[auth_service.verifikasi_id_token] Layanan autentikasi sementara tidak tersedia",
            ) from exc

        role = decoded.get("role")
        if role not in ("admin", "kasir"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="[auth_service.verifikasi_id_token] Akun tidak memiliki role admin/kasir yang sah",
            )

        nama_default = decoded.get("email") or ("Admin" if role == "admin" else "Kasir")
        return SessionUser(
            uid=str(decoded.get("uid", "")),
            role=role,
            nama=str(decoded.get("nama") or decoded.get("name") or nama_default),
            user_id=decoded.get("user_id"),
            email=decoded.get("email"),
        )


def get_auth_service() -> AuthService:
    """Dependency factory untuk AuthService agar mudah di-override saat pengujian."""
    return AuthService()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    auth_service: AuthService = Depends(get_auth_service),
) -> SessionUser:
    """Ambil SessionUser terautentikasi dari header Authorization Bearer."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="[auth_service.get_current_user] Token otorisasi tidak ditemukan",
        )
    return auth_service.verifikasi_id_token(credentials.credentials)


def require_admin(user: SessionUser = Depends(get_current_user)) -> SessionUser:
    """Guard backend: hanya role admin yang diizinkan mengakses endpoint ini."""
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="[auth_service.require_admin] Akses ditolak: khusus Admin",
        )
    return user


def require_staff(user: SessionUser = Depends(get_current_user)) -> SessionUser:
    """Guard backend: izinkan admin atau kasir yang sudah terautentikasi."""
    if user.role not in ("admin", "kasir"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="[auth_service.require_staff] Akses ditolak",
        )
    return user
