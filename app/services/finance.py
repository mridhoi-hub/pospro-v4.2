# Pusat seluruh rumus uang POSPro v4 (jangan duplikasi rumus uang di file lain).
# Dipanggil oleh manual_service, rekap_service, laporan, dan hutang_piutang.

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True)
class RingkasanRekap:
    """Hasil kalkulasi tutup kasir harian sesuai rumus POSPro v4."""

    kas_tunai_diharapkan: int
    selisih_kas: int
    selisih_qris: int
    omset_kotor: int


@dataclass(frozen=True)
class RingkasanLaba:
    """Hasil kalkulasi laba operasi dan laba bersih setelah modal mati."""

    laba_operasi: int
    laba_bersih: int


def hitung_manual_rupiah(angka_layar: str | int | float | Decimal) -> int:
    """Konversi angka di layar kalkulator manual ke Rupiah: angka_di_layar * 1000."""
    teks = str(angka_layar).strip().replace(",", ".")
    if not teks:
        return 0
    try:
        nilai = Decimal(teks)
    except InvalidOperation as exc:
        raise ValueError(f"[finance.hitung_manual_rupiah] Angka tidak valid: {angka_layar}") from exc

    if nilai < 0:
        raise ValueError("[finance.hitung_manual_rupiah] Angka kalkulator tidak boleh negatif")

    return int((nilai * Decimal(1000)).quantize(Decimal("1")))


def hitung_ringkasan_rekap(
    *,
    uang_fisik_laci: int,
    total_qris_livin: int,
    tunai_tercatat_app: int,
    qris_tercatat_app: int,
    cicilan_piutang_tunai: int = 0,
    cicilan_hutang_tunai_laci: int = 0,
    cicilan_piutang_qris: int = 0,
) -> RingkasanRekap:
    """Hitung kas tunai diharapkan, selisih kas, selisih QRIS, dan omset kotor."""
    qris_tercatat_total = int(qris_tercatat_app) + int(cicilan_piutang_qris)
    kas_diharapkan = (
        int(tunai_tercatat_app)
        + int(cicilan_piutang_tunai)
        - int(cicilan_hutang_tunai_laci)
    )
    selisih_kas = int(uang_fisik_laci) - kas_diharapkan
    selisih_qris = int(total_qris_livin) - qris_tercatat_total
    omset_kotor = int(uang_fisik_laci) + int(total_qris_livin)
    return RingkasanRekap(
        kas_tunai_diharapkan=kas_diharapkan,
        selisih_kas=selisih_kas,
        selisih_qris=selisih_qris,
        omset_kotor=omset_kotor,
    )


def hitung_laba(omset: int, pengeluaran: int, modal_mati: int = 0) -> RingkasanLaba:
    """Hitung Laba Operasi (omset - pengeluaran) dan Laba Bersih (- modal_mati)."""
    laba_operasi = int(omset) - int(pengeluaran)
    laba_bersih = laba_operasi - int(modal_mati)
    return RingkasanLaba(laba_operasi=laba_operasi, laba_bersih=laba_bersih)


def hitung_sisa_dan_status_hutang_piutang(
    *,
    nominal_awal: int,
    pembayaran: list[dict],
    jatuh_tempo: str | None,
    tgl_hari_ini_wib: str,
) -> tuple[int, int, str]:
    """Hitung total terbayar, sisa tagihan, dan status (belum_lunas/sebagian/terlambat/lunas)."""
    total_bayar = sum(int(p.get("nominal", 0) or 0) for p in pembayaran)
    sisa = max(0, int(nominal_awal) - total_bayar)

    if sisa == 0:
        status = "lunas"
    elif jatuh_tempo and tgl_hari_ini_wib > jatuh_tempo:
        status = "terlambat"
    elif total_bayar > 0:
        status = "sebagian"
    else:
        status = "belum_lunas"

    return total_bayar, sisa, status

