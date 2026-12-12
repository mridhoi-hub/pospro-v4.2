# Router halaman HTML Jinja2 untuk antarmuka POSPro v4.
# Dipanggil oleh browser untuk merender halaman login dan users pada Tahap 1.

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.config import get_settings

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(tags=["pages"])


def _konteks_dasar(request: Request, halaman_aktif: str, judul: str) -> dict[str, object]:
    """Susun konteks template standar termasuk konfigurasi publik Firebase Web SDK."""
    settings = get_settings()
    return {
        "request": request,
        "halaman_aktif": halaman_aktif,
        "judul": judul,
        "jam_buka": settings.jam_buka,
        "jam_tutup": settings.jam_tutup,
        "firebase_web_config": settings.firebase_web_config,
    }


@router.get("/", include_in_schema=False)
def beranda() -> RedirectResponse:
    """Arahkan rute akar ke halaman login pada Tahap 1."""
    return RedirectResponse(url="/login", status_code=302)


@router.get("/login", response_class=HTMLResponse)
def halaman_login(request: Request) -> HTMLResponse:
    """Render halaman login PIN kasir & Email/Password admin."""
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context=_konteks_dasar(request, "login", "Masuk — POSPro v4"),
    )


@router.get("/menu", response_class=HTMLResponse)
def halaman_menu(request: Request) -> HTMLResponse:
    """Render halaman grid menu POS."""
    return templates.TemplateResponse(
        request=request,
        name="menu.html",
        context=_konteks_dasar(request, "menu", "Menu — POSPro v4"),
    )


@router.get("/manual", response_class=HTMLResponse)
def halaman_manual(request: Request) -> HTMLResponse:
    """Render halaman kalkulator manual (angka layar x 1000) dan QRIS dinamis."""
    return templates.TemplateResponse(
        request=request,
        name="manual.html",
        context=_konteks_dasar(request, "manual", "Manual — POSPro v4"),
    )


@router.get("/kasir", response_class=HTMLResponse)
def halaman_kasir(request: Request) -> HTMLResponse:
    """Render halaman keranjang kasir, tahan pesanan, dan struk."""
    return templates.TemplateResponse(
        request=request,
        name="kasir.html",
        context=_konteks_dasar(request, "kasir", "Kasir — POSPro v4"),
    )


@router.get("/beli", response_class=HTMLResponse)
def halaman_beli(request: Request) -> HTMLResponse:
    """Render halaman pencatatan pembelian / pengeluaran multi-baris."""
    return templates.TemplateResponse(
        request=request,
        name="beli.html",
        context=_konteks_dasar(request, "beli", "Pengeluaran — POSPro v4"),
    )


@router.get("/tutup", response_class=HTMLResponse)
def halaman_tutup(request: Request) -> HTMLResponse:
    """Render halaman tutup kasir / rekap harian."""
    return templates.TemplateResponse(
        request=request,
        name="tutup.html",
        context=_konteks_dasar(request, "tutup", "Tutup Kasir — POSPro v4"),
    )


@router.get("/hutang", response_class=HTMLResponse)
def halaman_hutang(request: Request) -> HTMLResponse:
    """Render halaman pencatatan Hutang supplier & Piutang/Kasbon pelanggan."""
    return templates.TemplateResponse(
        request=request,
        name="hutang.html",
        context=_konteks_dasar(request, "hutang", "Hutang & Piutang — POSPro v4"),
    )


@router.get("/laporan", response_class=HTMLResponse)
def halaman_laporan(request: Request) -> HTMLResponse:
    """Render halaman Laporan penjualan, Laba Rugi, dan 5 grafik analitik."""
    return templates.TemplateResponse(
        request=request,
        name="laporan.html",
        context=_konteks_dasar(request, "laporan", "Laporan — POSPro v4"),
    )


@router.get("/users", response_class=HTMLResponse)
def halaman_users(request: Request) -> HTMLResponse:
    """Render halaman manajemen kasir (otorisasi dicek API & client guard)."""
    return templates.TemplateResponse(
        request=request,
        name="users.html",
        context=_konteks_dasar(request, "users", "Kelola Kasir — POSPro v4"),
    )


@router.get("/atur", response_class=HTMLResponse)
def halaman_atur(request: Request) -> HTMLResponse:
    """Render halaman pengaturan warung, layout struk, printer, kategori, dan menu (admin)."""
    return templates.TemplateResponse(
        request=request,
        name="atur.html",
        context=_konteks_dasar(request, "atur", "Pengaturan — POSPro v4"),
    )
