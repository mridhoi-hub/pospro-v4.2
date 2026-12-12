# Layanan bisnis Hutang (kp_hutang) dan Piutang (kp_piutang) beserta cicilan & integrasi kasir/beli/rekap.
# Dipanggil oleh routers/hutang.py, routers/piutang.py, routers/beli.py, dan routers/rekap.py.

from __future__ import annotations

from typing import Any, Callable, Literal

from fastapi import HTTPException

from app.config import format_tgl_wib, timestamp_detik_sekarang
from app.repositories.beli_repo import BeliRepo
from app.repositories.draft_repo import DraftRepo
from app.repositories.hutang_repo import HutangRepo
from app.repositories.menu_repo import MenuRepo
from app.repositories.piutang_repo import PiutangRepo
from app.schemas.auth import SessionUser
from app.schemas.hutang_piutang import (
    CicilanHutangRequest,
    CicilanPiutangRequest,
    HutangCreateRequest,
    HutangPiutangResponse,
    HutangPiutangUpdateRequest,
    KasbonKasirRequest,
    PiutangCreateRequest,
    RingkasanHutangPiutangResponse,
)
from app.services.finance import hitung_sisa_dan_status_hutang_piutang
from app.services.hutang_piutang_utils import (
    buat_csv_hp,
    filter_daftar_hp,
    hitung_agregasi_cicilan_harian,
    hitung_ringkasan_hp,
    ke_hp_response,
    susun_fields_update_hp,
)
from app.services.kasir_service import validasi_dan_hitung_items


class HutangPiutangService:
    """Logika bisnis kp_hutang dan kp_piutang; seluruh rumus sisa/status lewat finance.py."""

    def __init__(
        self,
        hutang_repo: HutangRepo | None = None,
        piutang_repo: PiutangRepo | None = None,
        beli_repo: BeliRepo | None = None,
        menu_repo: MenuRepo | None = None,
        draft_repo: DraftRepo | None = None,
    ) -> None:
        self._hutang_repo = hutang_repo or HutangRepo()
        self._piutang_repo = piutang_repo or PiutangRepo()
        self._beli_repo = beli_repo or BeliRepo()
        self._menu_repo = menu_repo or MenuRepo()
        self._draft_repo = draft_repo or DraftRepo()

    def list_hutang(self, status_filter: str = "", q: str = "") -> list[HutangPiutangResponse]:
        """Ambil daftar hutang dengan sisa & status terkini sesuai tanggal WIB."""
        hari_ini = format_tgl_wib()
        semua = [ke_hp_response(d, hari_ini) for d in self._hutang_repo.list_hutang()]
        return filter_daftar_hp(semua, status_filter=status_filter, q=q)

    def list_piutang(self, status_filter: str = "", q: str = "") -> list[HutangPiutangResponse]:
        """Ambil daftar piutang dengan sisa & status terkini sesuai tanggal WIB."""
        hari_ini = format_tgl_wib()
        semua = [ke_hp_response(d, hari_ini) for d in self._piutang_repo.list_piutang()]
        return filter_daftar_hp(semua, status_filter=status_filter, q=q)

    def ringkasan_berjalan(self) -> RingkasanHutangPiutangResponse:
        """Hitung total piutang & hutang yang masih berjalan (status != lunas)."""
        return hitung_ringkasan_hp(
            self._piutang_repo.list_piutang(),
            self._hutang_repo.list_hutang(),
            format_tgl_wib(),
        )

    def _bangun_dokumen_baru(
        self,
        *,
        nama_pihak: str,
        nominal_awal: int,
        tanggal: str,
        jatuh_tempo: str | None,
        keterangan: str,
        user: SessionUser,
        beli_id: str | None = None,
    ) -> dict[str, Any]:
        return {
            "nama_pihak": nama_pihak.strip(),
            "nominal_awal": int(nominal_awal),
            "pembayaran": [],
            "tanggal": tanggal,
            "jatuh_tempo": jatuh_tempo or None,
            "keterangan": keterangan.strip(),
            "beli_id": beli_id,
            "pencatat": user.nama,
            "pencatat_uid": user.uid,
            "ts": timestamp_detik_sekarang(),
        }

    def buat_hutang(self, payload: HutangCreateRequest, user: SessionUser) -> HutangPiutangResponse:
        """Catat hutang baru langsung dari halaman Hutang."""
        hari_ini = format_tgl_wib()
        doc = self._bangun_dokumen_baru(
            nama_pihak=payload.nama_pihak, nominal_awal=payload.nominal_awal,
            tanggal=payload.tanggal or hari_ini, jatuh_tempo=payload.jatuh_tempo,
            keterangan=payload.keterangan, user=user,
        )
        return ke_hp_response(self._hutang_repo.create_hutang(doc), hari_ini)

    def buat_hutang_dari_beli(
        self,
        *,
        beli_id: str,
        tgl: str,
        nama_pihak: str,
        nominal: int,
        jatuh_tempo: str | None,
        keterangan: str,
        user: SessionUser,
    ) -> str:
        """Dipanggil oleh BeliService ketika kasir/admin mencentang 'Belanja ini hutang'."""
        doc = self._bangun_dokumen_baru(
            nama_pihak=nama_pihak, nominal_awal=nominal, tanggal=tgl,
            jatuh_tempo=jatuh_tempo, keterangan=keterangan, user=user, beli_id=beli_id,
        )
        return str(self._hutang_repo.create_hutang(doc)["id"])

    def buat_piutang(self, payload: PiutangCreateRequest, user: SessionUser) -> HutangPiutangResponse:
        """Catat piutang/kasbon baru dari tab Piutang."""
        hari_ini = format_tgl_wib()
        doc = self._bangun_dokumen_baru(
            nama_pihak=payload.nama_pihak, nominal_awal=payload.nominal_awal,
            tanggal=payload.tanggal or hari_ini, jatuh_tempo=payload.jatuh_tempo,
            keterangan=payload.keterangan, user=user,
        )
        return ke_hp_response(self._piutang_repo.create_piutang(doc), hari_ini)

    def buat_kasbon_kasir(self, payload: KasbonKasirRequest, user: SessionUser) -> HutangPiutangResponse:
        """Catat kasbon dari keranjang Kasir ke kp_piutang tanpa membuat transaksi kp_jual."""
        menu_map = self._menu_repo.get_menu_map()
        items, total = validasi_dan_hitung_items(payload.items, menu_map)
        if payload.draft_id:
            self._draft_repo.claim_draft_atomic(payload.draft_id)

        hari_ini = format_tgl_wib()
        ringkas = ", ".join(f"{it.nama}x{it.qty}" for it in items)
        ket = payload.keterangan.strip() or f"Kasbon: {ringkas}"
        doc = self._bangun_dokumen_baru(
            nama_pihak=payload.nama_pihak, nominal_awal=total, tanggal=hari_ini,
            jatuh_tempo=payload.jatuh_tempo, keterangan=ket[:150], user=user,
        )
        doc["items"] = [it.model_dump() for it in items]
        return ke_hp_response(self._piutang_repo.create_piutang(doc), hari_ini)

    def _tambah_cicilan(
        self,
        *,
        existing: dict[str, Any] | None,
        nominal_bayar: int,
        metode: str,
        tanggal_bayar: str | None,
        user: SessionUser,
        updater: Callable[[dict[str, Any]], dict[str, Any] | None],
        asal: str,
    ) -> HutangPiutangResponse:
        if existing is None:
            raise HTTPException(status_code=404, detail=f"[{asal}] Catatan tidak ditemukan")

        hari_ini = format_tgl_wib()
        pembayaran_lama = list(existing.get("pembayaran") or [])
        _, sisa, _ = hitung_sisa_dan_status_hutang_piutang(
            nominal_awal=int(existing.get("nominal_awal", 0) or 0),
            pembayaran=pembayaran_lama,
            jatuh_tempo=existing.get("jatuh_tempo") or None,
            tgl_hari_ini_wib=hari_ini,
        )
        if nominal_bayar <= 0 or nominal_bayar > sisa:
            raise HTTPException(status_code=400, detail=f"[{asal}] Nominal cicilan harus 1..{sisa}")

        entri = {
            "tanggal": tanggal_bayar or hari_ini, "nominal": int(nominal_bayar),
            "metode": metode, "pencatat": user.nama, "ts": timestamp_detik_sekarang(),
        }
        updated = updater({"pembayaran": pembayaran_lama + [entri]})
        if updated is None:
            raise HTTPException(status_code=404, detail=f"[{asal}] Catatan tidak ditemukan")
        return ke_hp_response(updated, hari_ini)

    def catat_cicilan_hutang(
        self, hutang_id: str, payload: CicilanHutangRequest, user: SessionUser
    ) -> HutangPiutangResponse:
        """Bayar sebagian atau lunas hutang ke supplier; hapus tag HUTANG di kp_beli jika lunas."""
        hasil = self._tambah_cicilan(
            existing=self._hutang_repo.get_hutang_by_id(hutang_id),
            nominal_bayar=payload.nominal, metode=payload.metode, tanggal_bayar=payload.tanggal,
            user=user, updater=lambda f: self._hutang_repo.update_hutang(hutang_id, f),
            asal="hutang_piutang.catat_cicilan_hutang",
        )
        if hasil.status == "lunas" and hasil.beli_id:
            self._beli_repo.update_beli(hasil.beli_id, {"is_hutang": False})
        return hasil

    def catat_cicilan_piutang(
        self, piutang_id: str, payload: CicilanPiutangRequest, user: SessionUser
    ) -> HutangPiutangResponse:
        """Terima cicilan piutang dari pelanggan (tunai masuk laci atau QRIS)."""
        return self._tambah_cicilan(
            existing=self._piutang_repo.get_piutang_by_id(piutang_id),
            nominal_bayar=payload.nominal, metode=payload.metode, tanggal_bayar=payload.tanggal,
            user=user, updater=lambda f: self._piutang_repo.update_piutang(piutang_id, f),
            asal="hutang_piutang.catat_cicilan_piutang",
        )

    def update_hutang(self, hutang_id: str, payload: HutangPiutangUpdateRequest) -> HutangPiutangResponse:
        """Edit catatan hutang (khusus admin)."""
        existing = self._hutang_repo.get_hutang_by_id(hutang_id)
        if existing is None:
            raise HTTPException(status_code=404, detail="[hutang_piutang.update_hutang] Catatan tidak ditemukan")
        hari_ini = format_tgl_wib()
        fields = susun_fields_update_hp(existing, payload, hari_ini, "hutang_piutang.update_hutang")
        updated = self._hutang_repo.update_hutang(hutang_id, fields)
        return ke_hp_response(updated or existing, hari_ini)

    def delete_hutang(self, hutang_id: str) -> None:
        """Hapus catatan hutang (khusus admin)."""
        if not self._hutang_repo.delete_hutang(hutang_id):
            raise HTTPException(status_code=404, detail="[hutang_piutang.delete_hutang] Hutang tidak ditemukan")

    def update_piutang(self, piutang_id: str, payload: HutangPiutangUpdateRequest) -> HutangPiutangResponse:
        """Edit catatan piutang (khusus admin)."""
        existing = self._piutang_repo.get_piutang_by_id(piutang_id)
        if existing is None:
            raise HTTPException(status_code=404, detail="[hutang_piutang.update_piutang] Catatan tidak ditemukan")
        hari_ini = format_tgl_wib()
        fields = susun_fields_update_hp(existing, payload, hari_ini, "hutang_piutang.update_piutang")
        updated = self._piutang_repo.update_piutang(piutang_id, fields)
        return ke_hp_response(updated or existing, hari_ini)

    def delete_piutang(self, piutang_id: str) -> None:
        """Hapus catatan piutang (khusus admin)."""
        if not self._piutang_repo.delete_piutang(piutang_id):
            raise HTTPException(status_code=404, detail="[hutang_piutang.delete_piutang] Piutang tidak ditemukan")

    def agregasi_cicilan_harian(self, tgl: str) -> tuple[int, int, int]:
        """Hitung (cicilan_piutang_tunai, cicilan_piutang_qris, cicilan_hutang_tunai_laci) pada tgl."""
        return hitung_agregasi_cicilan_harian(
            self._piutang_repo.list_piutang(),
            self._hutang_repo.list_hutang(),
            tgl,
        )

    def export_csv(self, jenis: Literal["hutang", "piutang"]) -> str:
        """Hasilkan file CSV untuk riwayat hutang atau piutang."""
        if jenis == "hutang":
            return buat_csv_hp(self.list_hutang(), "Supplier")
        return buat_csv_hp(self.list_piutang(), "Pelanggan")


def get_hutang_piutang_service() -> HutangPiutangService:
    """Dependency factory agar router Beli, Rekap, Hutang, & Piutang memakai service terpadu."""
    return HutangPiutangService()
