# Skrip migrasi data lama pospro_v4.html ke skema POSPro v4 baru & setup custom claim admin.
# Jalankan manual di Terminal Mac: python3 scripts/migrate_legacy_firestore.py [--apply] [--admin-email ...]

from __future__ import annotations

import argparse
from datetime import datetime
import re
from typing import Any

import bcrypt
from dotenv import load_dotenv
from firebase_admin import auth as fb_auth

from app.config import WIB_TZ
from app.repositories.firestore_access import (
    firestore_delete,
    firestore_get,
    firestore_query,
    firestore_update,
)
from app.repositories.firestore_client import get_firestore_db


def _hash_pin_bcrypt(pin: str) -> str:
    return bcrypt.hashpw(pin.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def _parse_tgl_waktu_lama(waktu: str, ts: int) -> str:
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", waktu or "")
    if m:
        hari, bulan, tahun = m.groups()
        return f"{tahun}-{bulan.zfill(2)}-{hari.zfill(2)}"
    if ts > 0:
        return datetime.fromtimestamp(ts, tz=WIB_TZ).strftime("%Y-%m-%d")
    return ""


def migrasi_users(db: Any, apply: bool) -> int:
    """Konversi PIN plaintext di kp_users menjadi pin_hash bcrypt lalu hapus field pin."""
    diubah = 0
    for snap in firestore_query(db.collection("kp_users")):
        data = snap.to_dict() or {}
        pin_lama = str(data.get("pin", "")).strip()
        if pin_lama and not data.get("pin_hash"):
            diubah += 1
            print(f"[migrate.users] {snap.id} ({data.get('nama')}): hash PIN -> bcrypt")
            if apply:
                firestore_update(
                    snap.reference,
                    {
                        "pin_hash": _hash_pin_bcrypt(pin_lama),
                        "pin": None,
                        "role": "kasir",
                        "aktif": True,
                    },
                    db=db,
                    collection="kp_users",
                )
    return diubah


def migrasi_jual(db: Any, apply: bool) -> int:
    """Isi field tgl (YYYY-MM-DD WIB) untuk dokumen kp_jual lama yang hanya punya waktu/ts."""
    diubah = 0
    for snap in firestore_query(db.collection("kp_jual")):
        data = snap.to_dict() or {}
        if not data.get("tgl"):
            tgl = _parse_tgl_waktu_lama(str(data.get("waktu", "")), int(data.get("ts", 0) or 0))
            if tgl:
                diubah += 1
                if apply:
                    firestore_update(
                        snap.reference, {"tgl": tgl}, db=db, collection="kp_jual"
                    )
    print(f"[migrate.jual] Dokumen perlu backfill tgl: {diubah}")
    return diubah


def hapus_admin_cred_lama(db: Any, apply: bool) -> bool:
    """Hapus dokumen berbahaya kp_app/admin_cred peninggalan versi HTML lama."""
    ref = db.collection("kp_app").document("admin_cred")
    if firestore_get(ref).exists:
        print("[migrate.admin_cred] Ditemukan kp_app/admin_cred -> akan dihapus")
        if apply:
            firestore_delete(ref, db=db, collection="kp_app")
        return True
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrasi Firestore POSPro v4")
    parser.add_argument("--apply", action="store_true", help="Tulis perubahan ke Firestore (default dry-run)")
    parser.add_argument("--admin-email", default="", help="Email Firebase Auth untuk diberi custom claim role=admin")
    args = parser.parse_args()

    load_dotenv()
    db = get_firestore_db()
    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"[migrate] Memulai migrasi mode={mode}")

    migrasi_users(db, args.apply)
    migrasi_jual(db, args.apply)
    hapus_admin_cred_lama(db, args.apply)

    if args.admin_email:
        user = fb_auth.get_user_by_email(args.admin_email.strip())
        print(f"[migrate.auth] Set custom claim role=admin untuk {user.email} (uid={user.uid})")
        if args.apply:
            fb_auth.set_custom_user_claims(user.uid, {"role": "admin", "nama": user.display_name or "Admin"})

    print("[migrate] Selesai.")


if __name__ == "__main__":
    main()
