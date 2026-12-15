# Akses koleksi kp_rekap dengan jaminan maksimal 1 dokumen unik per tanggal (tgl).
# Dipanggil oleh app/services/rekap_service.py dan laporan.

from __future__ import annotations

from typing import Any

from app.repositories.base_repo import BaseFirestoreRepo
from app.repositories.firestore_client import get_firestore_db


def _ambil_tgl_dokumen(doc: dict[str, Any]) -> str:
    """Ambil tanggal YYYY-MM-DD dari field tgl atau fallback rekapTgl data lama."""
    tgl = str(doc.get("tgl") or doc.get("rekapTgl") or "").strip()
    return tgl


def _ambil_ts_dokumen(doc: dict[str, Any]) -> int:
    """Ambil timestamp numerik untuk pengurutan riwayat."""
    raw_ts = doc.get("ts")
    if isinstance(raw_ts, (int, float)):
        return int(raw_ts)
    doc_id = str(doc.get("id", ""))
    digits = "".join(ch for ch in doc_id if ch.isdigit())
    if digits:
        try:
            return int(digits)
        except ValueError:
            return 0
    return 0


class RekapRepo:
    """Repository untuk koleksi kp_rekap (unik per tgl YYYY-MM-DD)."""

    COLLECTION = "kp_rekap"

    def __init__(self, db: Any | None = None) -> None:
        self._repo = BaseFirestoreRepo(db or get_firestore_db(), self.COLLECTION)

    def list_rekap(self) -> list[dict[str, Any]]:
        """Ambil riwayat rekap diurutkan dari tanggal terbaru."""
        docs = self._repo.list_docs()
        return sorted(
            docs,
            key=lambda d: (_ambil_tgl_dokumen(d), _ambil_ts_dokumen(d)),
            reverse=True,
        )

    def get_rekap_by_id(self, rekap_id: str) -> dict[str, Any] | None:
        """Ambil satu dokumen rekap berdasarkan ID."""
        return self._repo.get_doc(rekap_id)

    def upsert_by_tgl(self, tgl: str, payload: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        """Simpan atau perbarui rekap untuk tanggal tertentu agar tidak terjadi omset ganda."""
        canonical_id = f"rekap_{tgl}"
        existing_canonical = self._repo.get_doc(canonical_id)
        duplikat_lama = [
            d for d in self._repo.list_docs()
            if _ambil_tgl_dokumen(d) == tgl and str(d.get("id", "")) != canonical_id
        ]

        diperbarui = existing_canonical is not None or len(duplikat_lama) > 0
        saved = self._repo.set_doc(canonical_id, payload, merge=False)

        # Bersihkan ID lama bertanggal sama jika berasal dari migrasi sebelum format rekap_{tgl}
        for dup in duplikat_lama:
            self._repo.delete_doc(str(dup["id"]))

        return saved, diperbarui

    def update_rekap(self, rekap_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
        """Perbarui rekap berdasarkan ID."""
        existing = self._repo.get_doc(rekap_id)
        if existing is None:
            return None
        if fields:
            self._repo.update_doc(rekap_id, fields)
        return {**existing, **fields, "id": rekap_id}

    def delete_rekap(self, rekap_id: str) -> bool:
        """Hapus rekap berdasarkan ID."""
        if self._repo.get_doc(rekap_id) is None:
            return False
        self._repo.delete_doc(rekap_id)
        return True
