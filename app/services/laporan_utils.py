# Helper periode tanggal WIB, ekstraksi jam WIB, ranking menu, dan generator CSV Laporan.
# Dipanggil oleh app/services/laporan_service.py agar kode layanan tetap ringkas.

from __future__ import annotations

import csv
from datetime import datetime, timedelta
import io
import re
from typing import Any

from fastapi import HTTPException

from app.config import WIB_TZ, format_tgl_wib, sekarang_wib
from app.schemas.beli import BeliItemResponse
from app.schemas.kasir import ItemPesananTersimpan
from app.schemas.laporan import JualLaporanItem, MenuTerlarisItem
from app.schemas.rekap import RekapItemResponse

KATEGORI_PENGELUARAN = ("Bahan Baku", "Operasional", "Peralatan", "Lainnya")


def tentukan_rentang_periode(periode: str, dari: str = "", sampai: str = "") -> tuple[str, str]:
    """Hitung rentang (dari, sampai) YYYY-MM-DD dalam zona waktu WIB."""
    wib = sekarang_wib()
    hari_ini = format_tgl_wib(wib)
    if periode == "hari":
        return hari_ini, hari_ini
    if periode == "minggu":
        # Samakan awal minggu (Minggu) dengan JS getDay() pada referensi pospro_v4.html
        mundur = (wib.weekday() + 1) % 7
        awal = (wib - timedelta(days=mundur)).strftime("%Y-%m-%d")
        return awal, hari_ini
    if periode == "bulan":
        return wib.strftime("%Y-%m-01"), hari_ini
    if periode == "custom":
        tgl_dari = dari or hari_ini
        tgl_sampai = sampai or hari_ini
        if tgl_dari > tgl_sampai:
            raise HTTPException(
                status_code=400,
                detail="[laporan_utils.tentukan_rentang_periode] Tanggal 'dari' tidak boleh melebihi 'sampai'",
            )
        return tgl_dari, tgl_sampai
    raise HTTPException(
        status_code=400,
        detail=f"[laporan_utils.tentukan_rentang_periode] Periode '{periode}' tidak dikenal",
    )


def ekstrak_tgl_dan_jam_wib(doc: dict[str, Any]) -> tuple[str, int]:
    """Ambil tanggal YYYY-MM-DD dan jam WIB (0..23) dari dokumen kp_jual baru maupun lama."""
    tgl = str(doc.get("tgl", "")).strip()
    waktu = str(doc.get("waktu", "")).strip()
    ts = int(doc.get("ts", 0) or 0)

    if not (len(tgl) == 10 and tgl[4] == "-"):
        m_tgl = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", waktu)
        if m_tgl:
            d, m, y = m_tgl.groups()
            tgl = f"{y}-{m.zfill(2)}-{d.zfill(2)}"
        elif ts > 0:
            tgl = datetime.fromtimestamp(ts, tz=WIB_TZ).strftime("%Y-%m-%d")

    m_jam = re.search(r"(\d{1,2})[:.](\d{2})", waktu)
    if m_jam:
        jam = int(m_jam.group(1)) % 24
    elif ts > 0:
        jam = datetime.fromtimestamp(ts, tz=WIB_TZ).hour
    else:
        jam = 12
    return tgl, jam


def _normalisasi_item_pesanan(it: Any) -> ItemPesananTersimpan:
    if isinstance(it, ItemPesananTersimpan):
        return it
    d = it if isinstance(it, dict) else {}
    qty = int(d.get("qty", d.get("jumlah", 1)) or 1)
    harga = int(d.get("harga", d.get("price", 0)) or 0)
    raw_sub = d.get("subtotal", d.get("total"))
    subtotal = int(raw_sub) if raw_sub is not None else (qty * harga)
    menu_id_raw = d.get("menu_id") or d.get("menuId") or d.get("id") or ""
    return ItemPesananTersimpan(
        menu_id=str(menu_id_raw),
        nama=str(d.get("nama") or d.get("name") or "Item"),
        harga=harga,
        qty=qty,
        subtotal=subtotal,
        ikon=str(d.get("ikon") or d.get("icon") or "🍽️"),
    )


def ke_jual_laporan_item(doc: dict[str, Any], tgl: str, jam_wib: int) -> JualLaporanItem:
    """Konversi dokumen kp_jual ke JualLaporanItem untuk grafik & daftar riwayat."""
    raw_items = doc.get("items") or []
    items = [_normalisasi_item_pesanan(it) for it in raw_items]
    return JualLaporanItem(
        id=str(doc.get("id", "")),
        tgl=tgl,
        ts=int(doc.get("ts", 0) or 0),
        waktu=str(doc.get("waktu", "")),
        jam_wib=jam_wib,
        items=items,
        itemLabel=str(doc.get("itemLabel", "") or "Transaksi"),
        total=int(doc.get("total", 0) or 0),
        bayar=int(doc.get("bayar", 0) or 0),
        kembalian=int(doc.get("kembalian", 0) or 0),
        metode=str(doc.get("metode", "tunai")),
        pencatat=str(doc.get("pencatat", "")),
    )


def hitung_top_menu(juals: list[JualLaporanItem], limit: int = 10) -> list[MenuTerlarisItem]:
    """Hitung peringkat top menu terlaris berdasarkan total qty terjual."""
    counter: dict[str, dict[str, Any]] = {}
    for trx in juals:
        for it in trx.items:
            if it.nama not in counter:
                counter[it.nama] = {"nama": it.nama, "ikon": it.ikon or "🍽️", "qty": 0, "omset": 0}
            counter[it.nama]["qty"] += int(it.qty)
            counter[it.nama]["omset"] += int(it.subtotal or (it.harga * it.qty))
    urut = sorted(counter.values(), key=lambda x: (x["qty"], x["omset"]), reverse=True)
    return [MenuTerlarisItem(**m) for m in urut[:limit]]


def buat_csv_laporan(
    jenis: str,
    juals: list[JualLaporanItem],
    rekaps: list[RekapItemResponse],
    belis: list[BeliItemResponse],
) -> str:
    """Bangun string CSV UTF-8 BOM untuk ekspor penjualan+rekap atau pengeluaran."""
    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf)
    if jenis == "jual":
        writer.writerow(["Waktu", "Tanggal", "Keterangan", "Metode", "Total", "Dibayar", "Kembalian", "Pencatat"])
        for j in juals:
            writer.writerow([j.waktu, j.tgl, j.itemLabel, j.metode, j.total, j.bayar, j.kembalian, j.pencatat])
        if rekaps:
            writer.writerow([])
            writer.writerow(["Rekap Tutup Kasir"])
            writer.writerow(["Tanggal", "Keterangan", "Uang Fisik Laci", "Total QRIS Livin", "Selisih Kas", "Selisih QRIS", "Omset Kotor"])
            for r in rekaps:
                writer.writerow([r.tgl, r.ket, r.uang_fisik_laci, r.total_qris_livin, r.selisih_kas, r.selisih_qris, r.omset_kotor])
        return buf.getvalue()

    writer.writerow(["Tanggal", "Keterangan", "Kategori", "Nominal", "Belanja Hutang", "Pencatat"])
    for b in belis:
        writer.writerow([b.tgl, b.ket, b.kat, b.nominal, "Ya" if b.is_hutang else "Tidak", b.pencatat])
    return buf.getvalue()
