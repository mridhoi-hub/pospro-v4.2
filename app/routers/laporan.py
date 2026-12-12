# Router API Laporan penjualan, Laba Rugi, grafik, dan ekspor CSV (akses staff & admin).
# Dipanggil oleh static/js/report.js dan tests/test_laporan.py.

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from app.schemas.auth import SessionUser
from app.schemas.laporan import LaporanLengkapResponse
from app.services.auth_service import require_staff
from app.services.laporan_service import LaporanService, get_laporan_service

router = APIRouter(prefix="/api/laporan", tags=["laporan"])


@router.get("", response_model=LaporanLengkapResponse)
def ambil_laporan(
    periode: str = Query(default="hari", pattern=r"^(hari|minggu|bulan|custom)$"),
    dari: str = Query(default="", pattern=r"^(\d{4}-\d{2}-\d{2})?$"),
    sampai: str = Query(default="", pattern=r"^(\d{4}-\d{2}-\d{2})?$"),
    _staff: SessionUser = Depends(require_staff),
    svc: LaporanService = Depends(get_laporan_service),
) -> LaporanLengkapResponse:
    """Ambil data laporan lengkap sesuai filter periode WIB."""
    return svc.ambil_laporan(periode=periode, dari=dari, sampai=sampai)


@router.get("/export")
def export_laporan_csv(
    jenis: Literal["jual", "beli"] = Query(default="jual"),
    periode: str = Query(default="hari", pattern=r"^(hari|minggu|bulan|custom)$"),
    dari: str = Query(default="", pattern=r"^(\d{4}-\d{2}-\d{2})?$"),
    sampai: str = Query(default="", pattern=r"^(\d{4}-\d{2}-\d{2})?$"),
    _staff: SessionUser = Depends(require_staff),
    svc: LaporanService = Depends(get_laporan_service),
) -> Response:
    """Ekspor CSV penjualan+rekap atau pengeluaran untuk periode terpilih."""
    isi, filename = svc.export_csv(jenis=jenis, periode=periode, dari=dari, sampai=sampai)
    return Response(
        content=isi,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
