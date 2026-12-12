# Pengujian konsistensi zona waktu Asia/Jakarta (WIB), termasuk batas tengah malam 00.30 WIB.
# Dijalankan lewat pytest.

from __future__ import annotations

from datetime import datetime, timezone

from app.config import format_tgl_wib, sekarang_wib


def test_tanggal_wib_pukul_0030_wib_tidak_mundur_ke_hari_sebelumnya() -> None:
    # 17:30 UTC pada 2026-03-10 adalah 00:30 WIB pada 2026-03-11
    waktu_utc = datetime(2026, 3, 10, 17, 30, 0, tzinfo=timezone.utc)
    waktu_wib = sekarang_wib(waktu_utc)

    assert waktu_wib.hour == 0
    assert waktu_wib.minute == 30
    assert format_tgl_wib(waktu_utc) == "2026-03-11"


def test_tanggal_wib_pukul_2359_wib_masih_hari_yang_sama() -> None:
    # 16:59 UTC pada 2026-03-10 adalah 23:59 WIB pada 2026-03-10
    waktu_utc = datetime(2026, 3, 10, 16, 59, 0, tzinfo=timezone.utc)
    assert format_tgl_wib(waktu_utc) == "2026-03-10"
