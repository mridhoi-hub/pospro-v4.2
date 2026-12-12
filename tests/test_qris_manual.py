# Pengujian CRC16-CCITT, QRIS dinamis Tag 54, dan rumus kalkulator manual (angka * 1000).
# Dijalankan lewat pytest.

from __future__ import annotations

from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest

from app.config import get_settings
from app.services.finance import hitung_manual_rupiah
from app.services.qris import buat_qris_dinamis, hitung_crc16_ccitt

SAMPLE_QRIS_BASE = (
    "00020101021126690021ID.CO.BANKMANDIRI.WWW01189360000801544727120211715447271240303UKE"
    "51440014ID.CO.QRIS.WWW0215ID10190043351790303UKE5204274153033605802ID"
    "5925Mie Ayam Bakso Bang Madun6014Semarang (Kab)61055066162070703A01"
)


def test_crc16_ccitt_standar() -> None:
    assert hitung_crc16_ccitt("123456789") == "29B1"


def test_qris_dinamis_tag_54_dan_crc16() -> None:
    hasil_15rb = buat_qris_dinamis(15000, qris_base=SAMPLE_QRIS_BASE)
    assert "010212" in hasil_15rb
    assert "010211" not in hasil_15rb
    assert "5405150005802ID" in hasil_15rb
    assert hasil_15rb[-8:-4] == "6304"
    assert hasil_15rb[-4:] == hitung_crc16_ccitt(hasil_15rb[:-4])

    hasil_jutaan = buat_qris_dinamis(1250000, qris_base=SAMPLE_QRIS_BASE)
    assert "540712500005802ID" in hasil_jutaan
    assert hasil_jutaan[-4:] == hitung_crc16_ccitt(hasil_jutaan[:-4])


def test_qris_dinamis_tolak_input_tidak_valid() -> None:
    with pytest.raises(HTTPException):
        buat_qris_dinamis(0, qris_base=SAMPLE_QRIS_BASE)
    with pytest.raises(HTTPException):
        buat_qris_dinamis(15000, qris_base="")


def test_kalkulator_manual_kali_seribu() -> None:
    assert hitung_manual_rupiah("15") == 15000
    assert hitung_manual_rupiah("2.5") == 2500
    assert hitung_manual_rupiah("0.5") == 500
    assert hitung_manual_rupiah("0") == 0
    with pytest.raises(ValueError):
        hitung_manual_rupiah("-5")


def test_api_manual_dan_qris_generate(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QRIS_BASE", SAMPLE_QRIS_BASE)
    get_settings.cache_clear()

    res_qr = client.post(
        "/api/qris/generate",
        json={"nominal": 25000},
        headers={"Authorization": "Bearer token-kasir"},
    )
    assert res_qr.status_code == 200
    qris_str = res_qr.json()["qris_string"]
    assert "5405250005802ID" in qris_str

    res_jual = client.post(
        "/api/manual/jual",
        json={
            "items": [
                {"keterangan": "Gorengan", "angka_layar": "5"},
                {"keterangan": "Es Teh", "angka_layar": "2.5"},
            ],
            "metode": "tunai-manual",
            "bayar": 10000,
        },
        headers={"Authorization": "Bearer token-kasir"},
    )
    assert res_jual.status_code == 201
    body = res_jual.json()
    assert body["total"] == 7500
    assert body["kembalian"] == 2500
    assert client.get("/manual").status_code == 200
    get_settings.cache_clear()
