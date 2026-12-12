# Layanan transaksi kasir (validasi total server, kp_draft transaksi atomik, dan kp_jual).
# Dipanggil oleh app/routers/kasir.py.

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.config import format_tgl_wib, sekarang_wib, timestamp_detik_sekarang
from app.repositories.app_repo import AppRepo
from app.repositories.draft_repo import DraftRepo
from app.repositories.jual_repo import JualRepo
from app.repositories.menu_repo import MenuRepo
from app.schemas.auth import SessionUser
from app.schemas.kasir import (
    DraftCreateRequest,
    DraftItemResponse,
    ItemPesananInput,
    ItemPesananTersimpan,
    JualCreateRequest,
    JualResponse,
    JualUpdateRequest,
)


def validasi_dan_hitung_items(
    items_input: list[ItemPesananInput],
    menu_map: dict[str, dict[str, Any]],
) -> tuple[list[ItemPesananTersimpan], int]:
    """Hitung ulang harga dan subtotal dari data kp_menu asli di server."""
    tersimpan: list[ItemPesananTersimpan] = []
    total = 0
    for item in items_input:
        menu_doc = menu_map.get(item.menu_id)
        if not menu_doc:
            raise HTTPException(
                status_code=400,
                detail=f"[kasir_service] Menu '{item.menu_id}' tidak ditemukan",
            )
        if not bool(menu_doc.get("aktif", True)):
            raise HTTPException(
                status_code=400,
                detail=f"[kasir_service] Menu '{menu_doc.get('nama', item.menu_id)}' sedang nonaktif",
            )

        harga = int(menu_doc.get("harga", 0) or 0)
        subtotal = harga * item.qty
        total += subtotal
        tersimpan.append(
            ItemPesananTersimpan(
                menu_id=str(menu_doc.get("id", item.menu_id)),
                ikon=str(menu_doc.get("ikon", "🍽️")),
                nama=str(menu_doc.get("nama", "")),
                harga=harga,
                qty=item.qty,
                subtotal=subtotal,
                notes=item.notes.strip(),
            )
        )
    return tersimpan, total


def _ke_draft_response(doc: dict[str, Any]) -> DraftItemResponse:
    raw_items = doc.get("items") or []
    items = [ItemPesananTersimpan(**it) for it in raw_items]
    return DraftItemResponse(
        id=str(doc.get("id", "")),
        label=str(doc.get("label", "Pesanan")),
        items=items,
        total=int(doc.get("total", 0) or 0),
        tgl=str(doc.get("tgl", "")),
        waktu=str(doc.get("waktu", "")),
        ts=int(doc.get("ts", 0) or 0),
        dibuat_oleh=str(doc.get("dibuat_oleh", "")),
    )


class KasirService:
    """Logika keranjang tahan pesanan (kp_draft) dan transaksi penjualan (kp_jual)."""

    def __init__(
        self,
        menu_repo: MenuRepo | None = None,
        draft_repo: DraftRepo | None = None,
        jual_repo: JualRepo | None = None,
        app_repo: AppRepo | None = None,
    ) -> None:
        self._menu_repo = menu_repo or MenuRepo()
        self._draft_repo = draft_repo or DraftRepo()
        self._jual_repo = jual_repo or JualRepo()
        self._app_repo = app_repo or AppRepo()

    def list_drafts(self) -> list[DraftItemResponse]:
        """Daftar seluruh pesanan yang sedang ditahan (untuk polling 5 detik)."""
        return [_ke_draft_response(d) for d in self._draft_repo.list_drafts()]

    def tahan_pesanan(self, payload: DraftCreateRequest, user: SessionUser) -> DraftItemResponse:
        """Simpan draft tahan pesanan ke kp_draft dengan total dihitung di server."""
        menu_map = self._menu_repo.get_menu_map()
        items, total = validasi_dan_hitung_items(payload.items, menu_map)
        wib = sekarang_wib()
        draft_ke = len(self._draft_repo.list_drafts()) + 1
        label = payload.label.strip() or f"Pesanan {draft_ke}"

        doc = self._draft_repo.create_draft(
            {
                "label": label,
                "items": [it.model_dump() for it in items],
                "total": total,
                "tgl": format_tgl_wib(wib),
                "waktu": wib.strftime("%H:%M"),
                "ts": timestamp_detik_sekarang(),
                "dibuat_oleh": user.nama,
            }
        )
        return _ke_draft_response(doc)

    def ambil_draft_atomik(self, draft_id: str) -> DraftItemResponse:
        """Ambil dan hapus draft dalam 1 transaksi atomik agar tidak diambil 2 kasir."""
        doc = self._draft_repo.claim_draft_atomic(draft_id)
        if doc is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="[kasir_service.ambil_draft_atomik] Draft sudah diambil kasir lain atau sudah dihapus.",
            )
        return _ke_draft_response(doc)

    def hapus_draft(self, draft_id: str) -> None:
        """Hapus draft tahan pesanan tanpa memasukkannya ke keranjang."""
        if not self._draft_repo.delete_draft(draft_id):
            raise HTTPException(status_code=404, detail="[kasir_service.hapus_draft] Draft tidak ditemukan")

    def _hitung_pembayaran(self, metode: str, bayar_input: int, total: int) -> tuple[int, int]:
        if metode == "tunai":
            if bayar_input < total:
                raise HTTPException(
                    status_code=400,
                    detail="[kasir_service.buat_transaksi_jual] Uang bayar kurang dari total tagihan",
                )
            return int(bayar_input), int(bayar_input) - total
        return total, 0

    def buat_transaksi_jual(self, payload: JualCreateRequest, user: SessionUser) -> JualResponse:
        """Validasi total, bayar, & kembalian di server lalu simpan ke kp_jual."""
        menu_map = self._menu_repo.get_menu_map()
        items, total = validasi_dan_hitung_items(payload.items, menu_map)
        bayar, kembalian = self._hitung_pembayaran(payload.metode, payload.bayar, total)

        if payload.draft_id:
            self._draft_repo.claim_draft_atomic(payload.draft_id)

        wib = sekarang_wib()
        item_label = ", ".join(f"{it.ikon}{it.nama}×{it.qty}" for it in items)
        record = {
            "tgl": format_tgl_wib(wib),
            "ts": timestamp_detik_sekarang(),
            "waktu": wib.strftime("%d/%m/%Y %H:%M:%S"),
            "items": [it.model_dump() for it in items],
            "itemLabel": item_label,
            "total": total,
            "bayar": bayar,
            "kembalian": kembalian,
            "metode": payload.metode,
            "pencatat": user.nama,
            "pencatat_uid": user.uid,
        }
        saved = self._jual_repo.create_jual(record)
        return JualResponse(id=str(saved["id"]), items=items, **{k: v for k, v in record.items() if k != "items" and k != "pencatat_uid"})

    def get_profil_struk(self) -> dict[str, Any]:
        """Ambil pengaturan tampilan struk dari kp_app/profil dengan nilai default aman."""
        profil = self._app_repo.get_setting("profil") or {}
        feed_raw = profil.get("print_feed", 3)
        try:
            print_feed = max(1, min(8, int(feed_raw)))
        except (TypeError, ValueError):
            print_feed = 3
        return {
            "nama": profil.get("nama") or "POSPro Warung",
            "alamat": profil.get("alamat") or "",
            "ucapan": profil.get("ucapan") or "Terima kasih!",
            "logo": profil.get("logo") or "",
            "subheader": profil.get("subheader") or "",
            "footer": profil.get("footer") or "",
            "print_lebar": profil.get("print_lebar") if profil.get("print_lebar") in ("58", "80") else "58",
            "print_font": profil.get("print_font") if profil.get("print_font") in ("small", "medium", "large") else "medium",
            "print_waktu": profil.get("print_waktu", True),
            "print_metode": profil.get("print_metode", True),
            "print_notes": profil.get("print_notes", True),
            "print_kasir": profil.get("print_kasir", True),
            "print_autocut": profil.get("print_autocut", True),
            "print_feed": print_feed,
            "print_ble_mode": profil.get("print_ble_mode") if profil.get("print_ble_mode") in ("universal", "fast") else "universal",
        }

    def update_jual(self, jual_id: str, payload: JualUpdateRequest) -> JualResponse:
        """Edit transaksi penjualan (khusus admin) beserta hitung ulang kembalian."""
        existing = self._jual_repo.get_jual_by_id(jual_id)
        if existing is None:
            raise HTTPException(status_code=404, detail="[kasir_service.update_jual] Transaksi tidak ditemukan")
        metode = payload.metode or str(existing.get("metode", "tunai"))
        total = int(payload.total) if payload.total is not None else int(existing.get("total", 0) or 0)
        bayar_raw = int(payload.bayar) if payload.bayar is not None else int(existing.get("bayar", total) or 0)
        bayar = total if metode in ("qris", "qris-manual") else max(total, bayar_raw)
        fields: dict[str, Any] = {
            "metode": metode,
            "total": total,
            "bayar": bayar,
            "kembalian": max(0, bayar - total) if metode in ("tunai", "tunai-manual") else 0,
        }
        if payload.itemLabel is not None:
            fields["itemLabel"] = payload.itemLabel.strip()
        if payload.tgl is not None:
            fields["tgl"] = payload.tgl
        updated = self._jual_repo.update_jual(jual_id, fields) or existing
        items = [ItemPesananTersimpan(**it) for it in (updated.get("items") or [])]
        return JualResponse(
            id=str(updated.get("id", jual_id)), tgl=str(updated.get("tgl", "")),
            ts=int(updated.get("ts", 0) or 0), waktu=str(updated.get("waktu", "")),
            items=items, itemLabel=str(updated.get("itemLabel", "")),
            total=int(updated.get("total", 0) or 0), bayar=int(updated.get("bayar", 0) or 0),
            kembalian=int(updated.get("kembalian", 0) or 0), metode=str(updated.get("metode", "tunai")),
            pencatat=str(updated.get("pencatat", "")),
        )

    def delete_jual(self, jual_id: str) -> None:
        """Hapus transaksi penjualan (khusus admin)."""
        if not self._jual_repo.delete_jual(jual_id):
            raise HTTPException(status_code=404, detail="[kasir_service.delete_jual] Transaksi tidak ditemukan")
