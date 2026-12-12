# Layanan transaksi kalkulator manual (angka_layar * 1000) yang disimpan ke kp_jual.
# Dipanggil oleh app/routers/manual.py dan diuji oleh tests/test_qris_manual.py.

from __future__ import annotations

from fastapi import HTTPException

from app.config import format_tgl_wib, sekarang_wib, timestamp_detik_sekarang
from app.repositories.jual_repo import JualRepo
from app.schemas.auth import SessionUser
from app.schemas.kasir import ItemPesananTersimpan, JualResponse
from app.schemas.manual import ManualJualRequest
from app.services.finance import hitung_manual_rupiah


class ManualService:
    """Logika pencatatan penjualan dari kalkulator manual ke koleksi kp_jual."""

    def __init__(self, jual_repo: JualRepo | None = None) -> None:
        self._jual_repo = jual_repo or JualRepo()

    def _konversi_items_manual(
        self, payload: ManualJualRequest
    ) -> tuple[list[ItemPesananTersimpan], int]:
        ikon = "💵" if payload.metode == "tunai-manual" else "📱"
        items: list[ItemPesananTersimpan] = []
        total = 0
        for idx, raw in enumerate(payload.items, start=1):
            try:
                nominal = hitung_manual_rupiah(raw.angka_layar)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            if nominal <= 0:
                raise HTTPException(
                    status_code=400,
                    detail=f"[manual_service] Nominal item ke-{idx} harus > 0",
                )
            nama = raw.keterangan.strip() or "Transaksi Manual"
            total += nominal
            items.append(
                ItemPesananTersimpan(
                    menu_id=f"manual-{idx}",
                    ikon=ikon,
                    nama=nama,
                    harga=nominal,
                    qty=1,
                    subtotal=nominal,
                    notes="",
                )
            )
        return items, total

    def _hitung_bayar_manual(self, metode: str, bayar_input: int, total: int) -> tuple[int, int]:
        if metode == "tunai-manual":
            if bayar_input < total:
                raise HTTPException(
                    status_code=400,
                    detail="[manual_service] Uang bayar kurang dari total tagihan",
                )
            return int(bayar_input), int(bayar_input) - total
        return total, 0

    def buat_transaksi_manual(self, payload: ManualJualRequest, user: SessionUser) -> JualResponse:
        """Hitung nominal Rupiah dari angka layar (x1000) dan validasi bayar di server."""
        items, total = self._konversi_items_manual(payload)
        bayar, kembalian = self._hitung_bayar_manual(payload.metode, payload.bayar, total)

        wib = sekarang_wib()
        item_label = ", ".join(it.nama for it in items)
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
        return JualResponse(
            id=str(saved["id"]),
            items=items,
            **{k: v for k, v in record.items() if k not in ("items", "pencatat_uid")},
        )
