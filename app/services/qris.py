# Pembangkit string QRIS dinamis dengan Tag 54 (nominal) dan CRC16-CCITT.
# Dipanggil oleh app/routers/manual.py dan diuji oleh tests/test_qris_manual.py.

from __future__ import annotations

import re

from fastapi import HTTPException

from app.config import get_settings


def hitung_crc16_ccitt(payload: str) -> str:
    """Hitung checksum CRC16-CCITT (poly 0x1021, init 0xFFFF) dalam 4 hex uppercase."""
    crc = 0xFFFF
    for ch in payload:
        crc ^= ord(ch) << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return f"{crc:04X}"


def _bersihkan_base_qris(qris_base: str) -> str:
    """Buang tag CRC lama (6304XXXX) bila ada dan pastikan format dasar valid."""
    dasar = qris_base.strip()
    if not dasar:
        raise HTTPException(
            status_code=400,
            detail="[qris.buat_qris_dinamis] QRIS_BASE belum dikonfigurasi di .env",
        )
    # Jika QRIS statis menyertakan 6304 + 4 hex di akhir, potong agar bisa dihitung ulang
    if len(dasar) > 8 and dasar[-8:-4] == "6304":
        dasar = dasar[:-8]
    return dasar


def buat_qris_dinamis(nominal: int, qris_base: str | None = None) -> str:
    """Ubah QRIS statis menjadi dinamis: 010211->010212, sisipkan Tag 54, dan CRC16 baru."""
    if not isinstance(nominal, int) or nominal <= 0:
        raise HTTPException(
            status_code=400,
            detail="[qris.buat_qris_dinamis] Nominal QRIS harus bilangan bulat > 0",
        )

    sumber = qris_base if qris_base is not None else get_settings().qris_base
    qris = _bersihkan_base_qris(sumber)

    # Ubah point of initiation method dari statis (11) ke dinamis (12)
    qris = qris.replace("010211", "010212", 1)

    # Hapus Tag 54 lama jika sudah ada agar tidak ganda
    qris = re.sub(r"54\d{2}\d+", "", qris)

    nom_str = str(nominal)
    tag_54 = f"54{len(nom_str):02d}{nom_str}"

    if "5802ID" in qris:
        qris = qris.replace("5802ID", f"{tag_54}5802ID", 1)
    else:
        qris = f"{qris}{tag_54}"

    payload_crc = f"{qris}6304"
    return f"{payload_crc}{hitung_crc16_ccitt(payload_crc)}"
