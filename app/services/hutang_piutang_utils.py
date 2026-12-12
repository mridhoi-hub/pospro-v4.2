# Helper mapping respons, filter, ringkasan berjalan, agregasi cicilan harian, & ekspor CSV.
# Dipanggil oleh app/services/hutang_piutang.py agar file layanan tetap ringkas.

from __future__ import annotations

import csv
import io
from typing import Any

from fastapi import HTTPException

from app.schemas.hutang_piutang import (
    HutangPiutangResponse,
    HutangPiutangUpdateRequest,
    PembayaranCicilanItem,
    RingkasanHutangPiutangResponse,
)
from app.services.finance import hitung_sisa_dan_status_hutang_piutang


def ke_hp_response(doc: dict[str, Any], tgl_hari_ini: str) -> HutangPiutangResponse:
    """Konversi dokumen Firestore kp_hutang/kp_piutang ke schema respons terhitung."""
    nominal_awal = int(doc.get("nominal_awal", 0) or 0)
    raw_pembayaran = doc.get("pembayaran") or []
    jatuh_tempo = doc.get("jatuh_tempo") or None
    total_bayar, sisa, status = hitung_sisa_dan_status_hutang_piutang(
        nominal_awal=nominal_awal,
        pembayaran=raw_pembayaran,
        jatuh_tempo=jatuh_tempo,
        tgl_hari_ini_wib=tgl_hari_ini,
    )
    pembayaran = [
        PembayaranCicilanItem(
            tanggal=str(p.get("tanggal", "")),
            nominal=int(p.get("nominal", 0) or 0),
            metode=str(p.get("metode", "tunai")),
            pencatat=str(p.get("pencatat", "")),
            ts=int(p.get("ts", 0) or 0),
        )
        for p in raw_pembayaran
    ]
    return HutangPiutangResponse(
        id=str(doc.get("id", "")),
        nama_pihak=str(doc.get("nama_pihak", "")),
        nominal_awal=nominal_awal,
        total_bayar=total_bayar,
        sisa=sisa,
        status=status,  # type: ignore[arg-type]
        tanggal=str(doc.get("tanggal", "")),
        jatuh_tempo=jatuh_tempo,
        keterangan=str(doc.get("keterangan", "")),
        pembayaran=pembayaran,
        beli_id=doc.get("beli_id"),
        pencatat=str(doc.get("pencatat", "")),
        ts=int(doc.get("ts", 0) or 0),
    )


def filter_daftar_hp(
    items: list[HutangPiutangResponse],
    status_filter: str = "",
    q: str = "",
) -> list[HutangPiutangResponse]:
    """Filter daftar berdasarkan status ('berjalan', 'lunas', dll) dan kata kunci nama/keterangan."""
    hasil = items
    if status_filter == "berjalan":
        hasil = [it for it in hasil if it.status != "lunas"]
    elif status_filter:
        hasil = [it for it in hasil if it.status == status_filter]

    kata = q.strip().lower()
    if kata:
        hasil = [
            it
            for it in hasil
            if kata in it.nama_pihak.lower() or kata in it.keterangan.lower()
        ]
    return hasil


def hitung_ringkasan_hp(
    piutang_docs: list[dict[str, Any]],
    hutang_docs: list[dict[str, Any]],
    hari_ini: str,
) -> RingkasanHutangPiutangResponse:
    """Hitung total berjalan & terlambat dari daftar dokumen mentah piutang dan hutang."""
    piutang_berjalan = [
        it for it in (ke_hp_response(d, hari_ini) for d in piutang_docs) if it.status != "lunas"
    ]
    hutang_berjalan = [
        it for it in (ke_hp_response(d, hari_ini) for d in hutang_docs) if it.status != "lunas"
    ]
    return RingkasanHutangPiutangResponse(
        piutang_berjalan_total=sum(p.sisa for p in piutang_berjalan),
        piutang_berjalan_jumlah=len(piutang_berjalan),
        piutang_terlambat_jumlah=sum(1 for p in piutang_berjalan if p.status == "terlambat"),
        hutang_berjalan_total=sum(h.sisa for h in hutang_berjalan),
        hutang_berjalan_jumlah=len(hutang_berjalan),
        hutang_terlambat_jumlah=sum(1 for h in hutang_berjalan if h.status == "terlambat"),
    )


def hitung_agregasi_cicilan_harian(
    piutang_docs: list[dict[str, Any]],
    hutang_docs: list[dict[str, Any]],
    tgl: str,
) -> tuple[int, int, int]:
    """Hitung (cicilan_piutang_tunai, cicilan_piutang_qris, cicilan_hutang_tunai_laci) pada tgl."""
    piutang_tunai = 0
    piutang_qris = 0
    for doc in piutang_docs:
        for p in doc.get("pembayaran") or []:
            if str(p.get("tanggal", "")) != tgl:
                continue
            nom = int(p.get("nominal", 0) or 0)
            if p.get("metode") == "tunai":
                piutang_tunai += nom
            elif p.get("metode") == "qris":
                piutang_qris += nom

    hutang_tunai_laci = 0
    for doc in hutang_docs:
        for p in doc.get("pembayaran") or []:
            if str(p.get("tanggal", "")) != tgl:
                continue
            if p.get("metode") == "tunai_laci":
                hutang_tunai_laci += int(p.get("nominal", 0) or 0)

    return piutang_tunai, piutang_qris, hutang_tunai_laci


def susun_fields_update_hp(
    existing: dict[str, Any],
    payload: HutangPiutangUpdateRequest,
    hari_ini: str,
    asal: str,
) -> dict[str, Any]:
    """Validasi dan susun dictionary field yang diubah admin untuk hutang/piutang."""
    saat_ini = ke_hp_response(existing, hari_ini)
    fields: dict[str, Any] = {}
    if payload.nama_pihak is not None:
        fields["nama_pihak"] = payload.nama_pihak.strip()
    if payload.nominal_awal is not None:
        if int(payload.nominal_awal) < saat_ini.total_bayar:
            raise HTTPException(
                status_code=400,
                detail=f"[{asal}] Nominal awal tidak boleh lebih kecil dari total sudah dibayar",
            )
        fields["nominal_awal"] = int(payload.nominal_awal)
    if payload.tanggal is not None:
        fields["tanggal"] = payload.tanggal
    if payload.jatuh_tempo is not None:
        fields["jatuh_tempo"] = payload.jatuh_tempo or None
    if payload.keterangan is not None:
        fields["keterangan"] = payload.keterangan.strip()
    return fields


def buat_csv_hp(items: list[HutangPiutangResponse], label_pihak: str) -> str:
    """Bangun string CSV ber-BOM UTF-8 untuk riwayat hutang atau piutang."""
    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf)
    writer.writerow(
        ["Tanggal", label_pihak, "Keterangan", "Nominal Awal", "Total Bayar", "Sisa", "Jatuh Tempo", "Status", "Pencatat"]
    )
    for it in items:
        writer.writerow(
            [it.tanggal, it.nama_pihak, it.keterangan, it.nominal_awal, it.total_bayar, it.sisa, it.jatuh_tempo or "-", it.status, it.pencatat]
        )
    return buf.getvalue()
