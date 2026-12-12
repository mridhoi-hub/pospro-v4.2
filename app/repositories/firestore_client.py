# Inisialisasi singleton Firebase Admin SDK (Firestore & Auth).
# Dipanggil oleh seluruh repository dan auth_service.

from __future__ import annotations

import logging
from typing import Any

import firebase_admin
from firebase_admin import auth as fb_auth
from firebase_admin import credentials, firestore

from app.config import get_settings

logger = logging.getLogger(__name__)

_db_instance: Any = None


def _pastikan_firebase_app() -> firebase_admin.App:
    """Inisialisasi Firebase App sekali saja agar tidak duplikat."""
    if firebase_admin._apps:
        return firebase_admin.get_app()

    settings = get_settings()
    options: dict[str, str] = {}
    if settings.firebase_project_id:
        options["projectId"] = settings.firebase_project_id

    try:
        if settings.google_application_credentials:
            cred = credentials.Certificate(settings.google_application_credentials)
            return firebase_admin.initialize_app(cred, options or None)
        return firebase_admin.initialize_app(options=options or None)
    except Exception as exc:
        logger.error("[firestore_client] Gagal inisialisasi Firebase Admin: %s", exc)
        raise RuntimeError(
            f"[firestore_client._pastikan_firebase_app] Gagal inisialisasi Firebase: {exc}"
        ) from exc


def get_firestore_db() -> Any:
    """Ambil klien Firestore dengan database ID yang dikonfigurasi."""
    global _db_instance
    if _db_instance is not None:
        return _db_instance

    app = _pastikan_firebase_app()
    settings = get_settings()
    db_id = (settings.firebase_database_id or "").strip()

    # Gunakan database default jika kosong atau '(default)', selain itu teruskan database_id
    if not db_id or db_id == "(default)":
        _db_instance = firestore.client(app=app)
    else:
        _db_instance = firestore.client(app=app, database_id=db_id)
    return _db_instance


def get_firebase_auth() -> Any:
    """Ambil modul Firebase Auth Admin setelah app terinisialisasi."""
    _pastikan_firebase_app()
    return fb_auth
