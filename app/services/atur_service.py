# Layanan pengaturan profil warung, modal mati, & layout struk pada koleksi kp_app/profil.
# Dipanggil oleh app/routers/atur.py.

from __future__ import annotations

from app.repositories.app_repo import AppRepo
from app.schemas.atur import ProfilWarungSchema


class AturService:
    """Baca dan simpan pengaturan warung pada dokumen kp_app/profil."""

    DOC_ID = "profil"

    def __init__(self, app_repo: AppRepo | None = None) -> None:
        self._app_repo = app_repo or AppRepo()

    def get_profil(self) -> ProfilWarungSchema:
        """Ambil pengaturan warung terkini dengan nilai default aman."""
        raw = self._app_repo.get_setting(self.DOC_ID) or {}
        feed_raw = raw.get("print_feed", 3)
        try:
            print_feed = max(1, min(8, int(feed_raw)))
        except (TypeError, ValueError):
            print_feed = 3
        return ProfilWarungSchema(
            nama=str(raw.get("nama") or "POSPro Warung"),
            alamat=str(raw.get("alamat") or ""),
            ucapan=str(raw.get("ucapan") or "Terima kasih!"),
            modal=int(raw.get("modal", 0) or 0),
            logo=str(raw.get("logo") or ""),
            subheader=str(raw.get("subheader") or ""),
            footer=str(raw.get("footer") or ""),
            print_lebar=raw.get("print_lebar") if raw.get("print_lebar") in ("58", "80") else "58",
            print_font=raw.get("print_font") if raw.get("print_font") in ("small", "medium", "large") else "medium",
            print_waktu=bool(raw.get("print_waktu", True)),
            print_metode=bool(raw.get("print_metode", True)),
            print_notes=bool(raw.get("print_notes", True)),
            print_kasir=bool(raw.get("print_kasir", True)),
            print_autocut=bool(raw.get("print_autocut", True)),
            print_feed=print_feed,
            print_ble_mode=raw.get("print_ble_mode") if raw.get("print_ble_mode") in ("universal", "fast") else "universal",
        )

    def simpan_profil(self, payload: ProfilWarungSchema) -> ProfilWarungSchema:
        """Simpan pembaruan profil warung, modal mati, & layout struk ke kp_app/profil."""
        data = payload.model_dump()
        data["nama"] = payload.nama.strip() or "POSPro Warung"
        data["alamat"] = payload.alamat.strip()
        data["ucapan"] = payload.ucapan.strip() or "Terima kasih!"
        data["logo"] = payload.logo.strip()
        data["subheader"] = payload.subheader.strip()
        data["footer"] = payload.footer.strip()
        self._app_repo.save_setting(self.DOC_ID, data)
        return self.get_profil()


def get_atur_service() -> AturService:
    """Dependency factory agar mudah di-override pada pytest."""
    return AturService()
