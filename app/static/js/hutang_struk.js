// Penyusun teks, tampilan, salin, share, dan hook cetak Bluetooth/sistem bukti pembayaran cicilan.
// Diimpor oleh static/js/hutang.js.

import { cetakBrowserThermal, kolomStruk, rataKiriKanan, tengahTeks } from "/static/js/struk.js";
import { formatRupiah, formatTanggalWib, showToast } from "/static/js/utils.js";

const LABEL_METODE = {
  tunai: "Tunai (Kasir)",
  qris: "QRIS",
  tunai_laci: "Tunai Laci",
  transfer: "Transfer Bank",
};

export function susunBuktiCicilan(jenis, catatan, bayarTerakhir, profilStruk = {}) {
  const p = profilStruk || {};
  const lebar = kolomStruk(p);
  const garis = "-".repeat(lebar);
  const tebal = "=".repeat(lebar);
  const header = (p.logo || p.nama || "POSPRO WARUNG").toUpperCase();
  const judul = jenis === "hutang" ? "BUKTI BAYAR HUTANG" : "BUKTI CICILAN KASBON";
  const labelPihak = jenis === "hutang" ? "Supplier" : "Pelanggan";
  const metode = LABEL_METODE[bayarTerakhir.metode] || bayarTerakhir.metode;
  const footer = p.footer || p.ucapan || "Terima kasih!";

  return [
    ...tengahTeks(header, lebar),
    ...tengahTeks(judul, lebar),
    tebal,
    rataKiriKanan(labelPihak, catatan.nama_pihak, lebar),
    rataKiriKanan("Tgl Bayar", formatTanggalWib(bayarTerakhir.tanggal), lebar),
    rataKiriKanan("Metode", metode, lebar),
    rataKiriKanan("Nominal", formatRupiah(bayarTerakhir.nominal), lebar),
    garis,
    rataKiriKanan("Tagihan", formatRupiah(catatan.nominal_awal), lebar),
    rataKiriKanan("Terbayar", formatRupiah(catatan.total_bayar), lebar),
    rataKiriKanan("Sisa", formatRupiah(catatan.sisa), lebar),
    rataKiriKanan("Status", catatan.status === "lunas" ? "LUNAS" : "BELUM LUNAS", lebar),
    tebal,
    rataKiriKanan("Pencatat", bayarTerakhir.pencatat || "-", lebar),
    ...tengahTeks(footer, lebar),
  ].join("\n");
}

export function pasangEventBuktiCicilan(getBuktiStateFn) {
  const modal = document.getElementById("modal-bukti-cicilan");
  if (!modal) return;

  document.getElementById("btn-bukti-tutup")?.addEventListener("click", () => {
    modal.classList.add("hidden");
  });

  document.getElementById("btn-bukti-salin")?.addEventListener("click", async () => {
    const { teks } = getBuktiStateFn();
    await navigator.clipboard.writeText(teks || "");
    showToast("Bukti cicilan disalin", "success");
  });

  document.getElementById("btn-bukti-share")?.addEventListener("click", async () => {
    const { teks } = getBuktiStateFn();
    if (navigator.share) {
      await navigator.share({ title: "Bukti Cicilan POSPro", text: teks || "" });
    } else {
      await navigator.clipboard.writeText(teks || "");
      showToast("Bukti cicilan disalin ke clipboard", "info");
    }
  });

  document.getElementById("btn-bukti-print")?.addEventListener("click", () => {
    const { teks, trxBukti, profilStruk } = getBuktiStateFn();
    if (typeof window.printBT === "function" && window.isBTConnected?.() && trxBukti) {
      window.printBT(trxBukti, profilStruk);
    } else if (teks) {
      cetakBrowserThermal(teks, profilStruk);
    } else {
      showToast("Bukti belum siap dicetak", "warning");
    }
  });
}
