# Layanan pencatatan, daftar, edit, dan hapus pengeluaran (koleksi kp_beli).
# Dipanggil oleh app/routers/beli.py.

from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from app.config import timestamp_detik_sekarang
from app.repositories.beli_repo import BeliRepo
from app.schemas.auth import SessionUser
from app.schemas.beli import (
    BeliBatchCreateRequest,
    BeliItemResponse,
    BeliUpdateRequest,
)


def _tanggal_beli(doc: dict[str, Any]) -> str:
    return str(doc.get("tgl") or doc.get("tanggal") or doc.get("beliTgl") or "")


def _ke_beli_response(
    doc: dict[str, Any],
    *,
    total_harian: int | None = None,
    jumlah_harian: int | None = None,
) -> BeliItemResponse:
    return BeliItemResponse(
        id=str(doc.get("id", "")),
        tgl=_tanggal_beli(doc),
        ts=int(doc.get("ts", 0) or 0),
        ket=str(doc.get("ket", "")),
        kat=str(doc.get("kat", "Lainnya")),
        nominal=int(doc.get("nominal", 0) or 0),
        is_hutang=bool(doc.get("is_hutang", False)),
        hutang_id=doc.get("hutang_id"),
        pencatat=str(doc.get("pencatat", "")),
        total_harian=total_harian,
        jumlah_harian=jumlah_harian,
    )


class BeliService:
    """Logika bisnis pengeluaran warung pada koleksi kp_beli."""

    def __init__(self, repo: BeliRepo | None = None, hutang_creator: Any | None = None) -> None:
        self._repo = repo or BeliRepo()
        # Hook untuk Tahap 5: callback pembuat dokumen kp_hutang saat is_hutang=True
        self._hutang_creator = hutang_creator

    def list_beli(self, limit: int = 100) -> list[BeliItemResponse]:
        """Ambil riwayat terbaru beserta total harian dari snapshot koleksi yang sama."""
        docs = self._repo.list_beli()
        totals: dict[str, int] = {}
        counts: dict[str, int] = {}
        for doc in docs:
            tgl = _tanggal_beli(doc)
            totals[tgl] = totals.get(tgl, 0) + int(doc.get("nominal", 0) or 0)
            counts[tgl] = counts.get(tgl, 0) + 1

        return [
            _ke_beli_response(
                doc,
                total_harian=totals[_tanggal_beli(doc)],
                jumlah_harian=counts[_tanggal_beli(doc)],
            )
            for doc in docs[:limit]
        ]

    def simpan_batch(
        self, payload: BeliBatchCreateRequest, user: SessionUser
    ) -> list[BeliItemResponse]:
        """Simpan satu atau banyak baris pengeluaran pada tanggal WIB yang sama."""
        hasil: list[BeliItemResponse] = []
        base_ts = timestamp_detik_sekarang()

        for idx, item in enumerate(payload.items):
            if item.is_hutang and not (item.nama_pihak and item.nama_pihak.strip()):
                raise HTTPException(
                    status_code=400,
                    detail="[beli_service.simpan_batch] Nama supplier wajib diisi untuk belanja hutang",
                )
            record: dict[str, Any] = {
                "tgl": payload.tgl,
                "ts": base_ts + idx,
                "ket": item.ket.strip(),
                "kat": item.kat,
                "nominal": int(item.nominal),
                "is_hutang": bool(item.is_hutang),
                "hutang_id": None,
                "pencatat": user.nama,
                "pencatat_uid": user.uid,
            }
            saved = self._repo.create_beli(record)
            if item.is_hutang and self._hutang_creator is not None:
                hutang_id = self._hutang_creator(
                    beli_id=str(saved["id"]),
                    tgl=payload.tgl,
                    nama_pihak=item.nama_pihak.strip(),  # type: ignore[union-attr]
                    nominal=int(item.nominal),
                    jatuh_tempo=item.jatuh_tempo,
                    keterangan=item.ket.strip(),
                    user=user,
                )
                self._repo.update_beli(str(saved["id"]), {"hutang_id": hutang_id})
                saved["hutang_id"] = hutang_id
            hasil.append(_ke_beli_response(saved))

        return hasil

    def update_beli(self, beli_id: str, payload: BeliUpdateRequest) -> BeliItemResponse:
        """Edit catatan pengeluaran (khusus admin)."""
        fields: dict[str, Any] = {}
        if payload.tgl is not None:
            fields["tgl"] = payload.tgl
        if payload.ket is not None:
            fields["ket"] = payload.ket.strip()
        if payload.kat is not None:
            fields["kat"] = payload.kat
        if payload.nominal is not None:
            fields["nominal"] = int(payload.nominal)

        updated = self._repo.update_beli(beli_id, fields)
        if updated is None:
            raise HTTPException(status_code=404, detail="[beli_service.update_beli] Pengeluaran tidak ditemukan")
        return _ke_beli_response(updated)

    def delete_beli(self, beli_id: str) -> None:
        """Hapus catatan pengeluaran (khusus admin)."""
        if not self._repo.delete_beli(beli_id):
            raise HTTPException(status_code=404, detail="[beli_service.delete_beli] Pengeluaran tidak ditemukan")
