# Konfigurasi aplikasi dan utilitas waktu WIB (Asia/Jakarta).
# Dipanggil oleh main.py, repositories, services, dan routers.

from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict

WIB_TZ = ZoneInfo("Asia/Jakarta")


class Settings(BaseSettings):
    """Pengaturan aplikasi yang dibaca dari environment (.env)."""

    app_env: str = "development"
    app_port: int = 8000
    tz: str = "Asia/Jakarta"
    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000"

    firebase_project_id: str = ""
    firebase_database_id: str = "(default)"
    google_application_credentials: str = ""

    firebase_web_api_key: str = ""
    firebase_web_auth_domain: str = ""
    firebase_web_project_id: str = ""
    firebase_web_app_id: str = ""

    qris_base: str = ""

    # Aturan operasional warung dan keamanan PIN kasir
    jam_buka: str = "09:00"
    jam_tutup: str = "21:00"
    pin_max_gagal: int = 5
    pin_kunci_detik: int = 300

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Pecah daftar origin CORS yang diizinkan tanpa wildcard."""
        items = [item.strip() for item in self.cors_origins.split(",")]
        return [item for item in items if item and item != "*"]

    @property
    def firebase_web_config(self) -> dict[str, str]:
        """Konfigurasi publik Firebase JS SDK (tanpa rahasia server)."""
        project_id = self.firebase_web_project_id or self.firebase_project_id
        return {
            "apiKey": self.firebase_web_api_key,
            "authDomain": self.firebase_web_auth_domain,
            "projectId": project_id,
            "appId": self.firebase_web_app_id,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Ambil singleton konfigurasi aplikasi."""
    return Settings()


def sekarang_wib(now_utc: datetime | None = None) -> datetime:
    """Kembalikan waktu saat ini dalam zona Asia/Jakarta (WIB)."""
    if now_utc is None:
        return datetime.now(tz=WIB_TZ)
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=timezone.utc)
    return now_utc.astimezone(WIB_TZ)


def format_tgl_wib(dt: datetime | None = None) -> str:
    """Format tanggal WIB ke YYYY-MM-DD tanpa parsing teks lokal."""
    waktu = sekarang_wib(dt)
    return waktu.strftime("%Y-%m-%d")


def timestamp_detik_sekarang() -> int:
    """Timestamp epoch detik (UTC) untuk perbandingan lockout yang konsisten."""
    return int(datetime.now(tz=timezone.utc).timestamp())
