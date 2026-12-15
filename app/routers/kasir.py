# Router API keranjang kasir: tahan pesanan (kp_draft), transaksi jual (kp_jual), dan profil struk.
# Dipanggil oleh static/js/cart.js dan tests/test_menu_kasir.py.

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, status

from app.schemas.auth import SessionUser
from app.schemas.common import PesanResponse
from app.schemas.kasir import (
    DraftCreateRequest,
    DraftItemResponse,
    JualCreateRequest,
    JualResponse,
    JualUpdateRequest,
)
from app.services.auth_service import require_admin, require_staff
from app.services.kasir_service import KasirService

router = APIRouter(tags=["kasir"])


def get_kasir_service() -> KasirService:
    """Dependency factory agar mudah di-override pada pytest."""
    return KasirService()


@router.get("/api/draft", response_model=list[DraftItemResponse])
def list_drafts(
    _staff: SessionUser = Depends(require_staff),
    kasir_service: KasirService = Depends(get_kasir_service),
) -> list[DraftItemResponse]:
    """Ambil seluruh pesanan yang ditahan saat halaman kasir dimuat atau difokuskan."""
    return kasir_service.list_drafts()


@router.post("/api/draft", response_model=DraftItemResponse, status_code=status.HTTP_201_CREATED)
def tahan_pesanan(
    payload: DraftCreateRequest,
    staff: SessionUser = Depends(require_staff),
    kasir_service: KasirService = Depends(get_kasir_service),
) -> DraftItemResponse:
    """Simpan draft tahan pesanan ke kp_draft."""
    return kasir_service.tahan_pesanan(payload, staff)


@router.post("/api/draft/{draft_id}/ambil", response_model=DraftItemResponse)
def ambil_draft_atomik(
    draft_id: str,
    _staff: SessionUser = Depends(require_staff),
    kasir_service: KasirService = Depends(get_kasir_service),
) -> DraftItemResponse:
    """Ambil dan hapus draft secara atomik (menolak 409 jika sudah diambil kasir lain)."""
    return kasir_service.ambil_draft_atomik(draft_id)


@router.delete("/api/draft/{draft_id}", response_model=PesanResponse)
def hapus_draft(
    draft_id: str,
    _staff: SessionUser = Depends(require_staff),
    kasir_service: KasirService = Depends(get_kasir_service),
) -> PesanResponse:
    """Hapus draft tahan pesanan."""
    kasir_service.hapus_draft(draft_id)
    return PesanResponse(pesan="Draft pesanan dihapus")


@router.post("/api/jual", response_model=JualResponse, status_code=status.HTTP_201_CREATED)
def buat_transaksi_jual(
    payload: JualCreateRequest,
    staff: SessionUser = Depends(require_staff),
    kasir_service: KasirService = Depends(get_kasir_service),
) -> JualResponse:
    """Proses pembayaran tunai/QRIS dengan perhitungan total & kembalian di server."""
    return kasir_service.buat_transaksi_jual(payload, staff)


@router.patch("/api/jual/{jual_id}", response_model=JualResponse)
def update_transaksi_jual(
    jual_id: str,
    payload: JualUpdateRequest,
    _admin: SessionUser = Depends(require_admin),
    kasir_service: KasirService = Depends(get_kasir_service),
) -> JualResponse:
    """Edit transaksi penjualan (khusus admin)."""
    return kasir_service.update_jual(jual_id, payload)


@router.delete("/api/jual/{jual_id}", response_model=PesanResponse)
def delete_transaksi_jual(
    jual_id: str,
    _admin: SessionUser = Depends(require_admin),
    kasir_service: KasirService = Depends(get_kasir_service),
) -> PesanResponse:
    """Hapus transaksi penjualan (khusus admin)."""
    kasir_service.delete_jual(jual_id)
    return PesanResponse(pesan="Transaksi penjualan berhasil dihapus")


@router.get("/api/profil-struk")
def get_profil_struk(
    _staff: SessionUser = Depends(require_staff),
    kasir_service: KasirService = Depends(get_kasir_service),
) -> dict[str, Any]:
    """Ambil pengaturan profil toko dan layout struk untuk dicetak/share."""
    return kasir_service.get_profil_struk()
