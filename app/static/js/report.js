// Pengendali halaman Laporan: filter periode, kartu statistik, Laba Rugi, grafik, CSV, & edit admin.
// Dimuat oleh templates/laporan.html.

import { apiRequest, downloadApiCsv } from "/static/js/api.js";
import { tungguSesiSiap } from "/static/js/auth.js";
import { renderGrafikLaporan } from "/static/js/charts.js";
import { renderHistoryBeli, renderHistoryJual, renderHistoryRekap } from "/static/js/laporan_history.js";
import { pasangEventStruk, susunTeksStruk } from "/static/js/struk.js";
import { formatRupiah, formatTanggalWib, showConfirmModal, showToast, tanggalWibHariIni } from "/static/js/utils.js";

const state = {
  isAdmin: false,
  periode: "hari",
  chartTab: "omset",
  laporan: null,
  profilStruk: null,
  lastStrukTxt: "",
  lastTrx: null,
};

function tambahBarisLr(parent, label, nilai, cls = "") {
  const row = document.createElement("div");
  row.className = `flex items-center justify-between px-4 py-2.5 text-xs border-b border-[#E5E1D8]/70 ${cls}`;
  const l = document.createElement("span");
  l.textContent = label;
  const v = document.createElement("span");
  v.className = "font-mono font-extrabold";
  v.textContent = typeof nilai === "string" ? nilai : formatRupiah(nilai);
  row.append(l, v);
  parent.appendChild(row);
}

function tambahHeadLr(parent, judul) {
  const h = document.createElement("div");
  h.className = "px-4 py-2 bg-[#F7F6F2] text-[10px] font-extrabold uppercase tracking-wider text-[#6B6459] border-b border-[#E5E1D8]";
  h.textContent = judul;
  parent.appendChild(h);
}

function renderLabaRugi(r) {
  const card = document.getElementById("laba-rugi-card");
  card.innerHTML = "";
  tambahHeadLr(card, "Pendapatan — Cash");
  tambahBarisLr(card, "Tunai via App (POS + Manual)", r.tunai_pos, "text-[#15803D]");
  if (r.penyesuaian_cash_rekap !== 0) tambahBarisLr(card, "Penyesuaian Tutup Kasir / Laci", r.penyesuaian_cash_rekap, "text-[#B45309]");
  tambahBarisLr(card, "Total Cash", r.total_cash, "font-extrabold bg-[#F7F6F2]/70 text-[#15803D]");

  tambahHeadLr(card, "Pendapatan — QRIS");
  tambahBarisLr(card, "QRIS via App", r.qris_pos, "text-[#1D4ED8]");
  if (r.penyesuaian_qris_rekap !== 0) tambahBarisLr(card, "Penyesuaian QRIS Livin / Stiker", r.penyesuaian_qris_rekap, "text-[#B45309]");
  tambahBarisLr(card, "Total QRIS", r.total_qris, "font-extrabold bg-[#F7F6F2]/70 text-[#1D4ED8]");

  tambahBarisLr(card, "Omset Kotor", r.omset_kotor, "bg-[#ECFDF5] text-[#15803D] font-extrabold text-sm");
  tambahHeadLr(card, "Pengeluaran");
  Object.entries(r.pengeluaran_per_kategori || {}).forEach(([k, v]) => {
    if (v > 0) tambahBarisLr(card, k, v, "text-[#DC2626]");
  });
  tambahBarisLr(card, "Total Pengeluaran", r.total_pengeluaran, "font-extrabold bg-[#F7F6F2]/70 text-[#DC2626]");
  tambahBarisLr(card, "Laba Operasi", r.laba_operasi, r.laba_operasi >= 0 ? "bg-[#ECFDF5] text-[#15803D] font-extrabold" : "bg-[#FEF2F2] text-[#DC2626] font-extrabold");

  if (r.modal_mati > 0) {
    tambahHeadLr(card, "Modal Mati");
    tambahBarisLr(card, "Modal Awal", r.modal_mati);
    tambahBarisLr(card, "Sudah Kembali?", r.modal_sudah_kembali ? "Sudah ✓" : "Belum");
    tambahBarisLr(card, "Laba Bersih", r.laba_bersih, r.laba_bersih >= 0 ? "bg-[#ECFDF5] text-[#15803D] font-extrabold" : "bg-[#FEF2F2] text-[#DC2626] font-extrabold");
  }
}

function renderLaporan() {
  const data = state.laporan;
  if (!data) return;
  const r = data.ringkasan;
  document.getElementById("lap-trx").textContent = String(r.jumlah_transaksi);
  document.getElementById("lap-omset").textContent = formatRupiah(r.omset_kotor);
  document.getElementById("lap-cash").textContent = formatRupiah(r.total_cash);
  document.getElementById("lap-qris").textContent = formatRupiah(r.total_qris);
  document.getElementById("lap-beli").textContent = formatRupiah(r.total_pengeluaran);
  const labaEl = document.getElementById("lap-laba");
  labaEl.textContent = formatRupiah(r.laba_bersih);
  labaEl.className = `text-lg sm:text-xl font-extrabold font-mono mt-1 ${r.laba_bersih >= 0 ? "text-[#15803D]" : "text-[#DC2626]"}`;

  const hp = data.ringkasan_hp;
  document.getElementById("lap-piutang-total").textContent = formatRupiah(hp.piutang_berjalan_total);
  document.getElementById("lap-piutang-meta").textContent = `${hp.piutang_berjalan_jumlah} kasbon aktif →`;
  const pLate = document.getElementById("lap-piutang-late");
  pLate.classList.toggle("hidden", !hp.piutang_terlambat_jumlah);
  pLate.textContent = `${hp.piutang_terlambat_jumlah} terlambat`;

  document.getElementById("lap-hutang-total").textContent = formatRupiah(hp.hutang_berjalan_total);
  document.getElementById("lap-hutang-meta").textContent = `${hp.hutang_berjalan_jumlah} hutang supplier aktif →`;
  const hLate = document.getElementById("lap-hutang-late");
  hLate.classList.toggle("hidden", !hp.hutang_terlambat_jumlah);
  hLate.textContent = `${hp.hutang_terlambat_jumlah} terlambat`;

  renderLabaRugi(r);
  renderGrafikLaporan(state.chartTab, data);

  const aksi = {
    onReprint: (j) => {
      state.lastTrx = j;
      state.lastStrukTxt = susunTeksStruk(j, state.profilStruk);
      document.getElementById("struk-box").textContent = state.lastStrukTxt;
      document.getElementById("modal-struk").classList.remove("hidden");
    },
    onEditJual: (j) => {
      document.getElementById("edit-jual-id").value = j.id;
      document.getElementById("edit-jual-label").value = j.itemLabel;
      document.getElementById("edit-jual-total").value = j.total;
      document.getElementById("edit-jual-metode").value = j.metode;
      document.getElementById("modal-edit-jual").classList.remove("hidden");
    },
    onDelJual: (j) => hapusItem("Hapus Transaksi", `Hapus transaksi "${j.itemLabel}"?`, `/api/jual/${encodeURIComponent(j.id)}`),
    onEditRekap: (rek) => {
      document.getElementById("edit-rekap-id").value = rek.id;
      document.getElementById("edit-rekap-ket").value = rek.ket;
      document.getElementById("edit-rekap-fisik").value = rek.uang_fisik_laci;
      document.getElementById("edit-rekap-livin").value = rek.total_qris_livin;
      document.getElementById("modal-edit-rekap").classList.remove("hidden");
    },
    onDelRekap: (rek) => hapusItem("Hapus Rekap", `Hapus rekap ${formatTanggalWib(rek.tgl)}?`, `/api/rekap/${encodeURIComponent(rek.id)}`),
    onEditBeli: (b) => {
      document.getElementById("edit-beli-id").value = b.id;
      document.getElementById("edit-beli-ket").value = b.ket;
      document.getElementById("edit-beli-kat").value = b.kat;
      document.getElementById("edit-beli-nom").value = b.nominal;
      document.getElementById("modal-edit-beli").classList.remove("hidden");
    },
    onDelBeli: (b) => hapusItem("Hapus Pengeluaran", `Hapus pengeluaran "${b.ket}"?`, `/api/beli/${encodeURIComponent(b.id)}`),
  };
  renderHistoryJual(data.juals, state.isAdmin, aksi);
  renderHistoryRekap(data.rekaps, state.isAdmin, aksi);
  renderHistoryBeli(data.belis, state.isAdmin, aksi);
}

async function hapusItem(judul, pesan, endpoint) {
  const ok = await showConfirmModal(judul, pesan, "Ya, Hapus");
  if (!ok) return;
  try {
    await apiRequest(endpoint, { method: "DELETE" });
    showToast("Data berhasil dihapus", "success");
    await muatLaporan();
  } catch (err) { showToast(err.message, "error"); }
}

function queryPeriode() {
  const dari = document.getElementById("lap-dari").value;
  const sampai = document.getElementById("lap-sampai").value;
  const p = new URLSearchParams({ periode: state.periode });
  if (state.periode === "custom" && dari && sampai) { p.set("dari", dari); p.set("sampai", sampai); }
  return p.toString();
}

async function muatLaporan() {
  try {
    state.laporan = await apiRequest(`/api/laporan?${queryPeriode()}`);
    renderLaporan();
  } catch (err) { showToast(err.message, "error"); }
}

document.querySelectorAll("#periode-pills button").forEach((btn) => {
  btn.addEventListener("click", () => {
    state.periode = btn.dataset.periode;
    document.querySelectorAll("#periode-pills button").forEach((b) => {
      b.className = b.dataset.periode === state.periode
        ? "py-2 rounded-lg bg-[#C84B24] text-white text-xs font-extrabold shadow-xs transition cursor-pointer"
        : "py-2 rounded-lg text-[#6B6459] hover:text-[#1C1917] text-xs font-extrabold transition cursor-pointer";
    });
    document.getElementById("custom-date-row").classList.toggle("hidden", state.periode !== "custom");
    muatLaporan();
  });
});

document.getElementById("lap-dari").addEventListener("change", muatLaporan);
document.getElementById("lap-sampai").addEventListener("change", muatLaporan);

document.querySelectorAll("#chart-tabs button").forEach((btn) => {
  btn.addEventListener("click", () => {
    state.chartTab = btn.dataset.chart;
    document.querySelectorAll("#chart-tabs button").forEach((b) => {
      b.className = b.dataset.chart === state.chartTab
        ? "shrink-0 px-3.5 py-1.5 rounded-full bg-[#C84B24] text-white text-xs font-extrabold shadow-xs transition cursor-pointer"
        : "shrink-0 px-3.5 py-1.5 rounded-full bg-[#F0EEE8] hover:bg-[#E5E1D8] text-[#6B6459] text-xs font-extrabold transition cursor-pointer";
    });
    if (state.laporan) renderGrafikLaporan(state.chartTab, state.laporan);
  });
});

document.getElementById("btn-export-jual").addEventListener("click", async () => {
  try { await downloadApiCsv(`/api/laporan/export?jenis=jual&${queryPeriode()}`, `penjualan_${state.periode}.csv`); showToast("CSV Penjualan diunduh", "success"); }
  catch (err) { showToast(err.message, "error"); }
});
document.getElementById("btn-export-beli").addEventListener("click", async () => {
  try { await downloadApiCsv(`/api/laporan/export?jenis=beli&${queryPeriode()}`, `pengeluaran_${state.periode}.csv`); showToast("CSV Pengeluaran diunduh", "success"); }
  catch (err) { showToast(err.message, "error"); }
});

document.getElementById("btn-batal-edit-jual").addEventListener("click", () => document.getElementById("modal-edit-jual").classList.add("hidden"));
document.getElementById("form-edit-jual").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("edit-jual-id").value;
  try {
    await apiRequest(`/api/jual/${encodeURIComponent(id)}`, { method: "PATCH", body: { itemLabel: document.getElementById("edit-jual-label").value.trim(), total: parseInt(document.getElementById("edit-jual-total").value, 10), metode: document.getElementById("edit-jual-metode").value } });
    document.getElementById("modal-edit-jual").classList.add("hidden");
    showToast("Transaksi diperbarui", "success");
    await muatLaporan();
  } catch (err) { showToast(err.message, "error"); }
});

document.getElementById("btn-batal-edit-rekap").addEventListener("click", () => document.getElementById("modal-edit-rekap").classList.add("hidden"));
document.getElementById("form-edit-rekap").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("edit-rekap-id").value;
  try {
    await apiRequest(`/api/rekap/${encodeURIComponent(id)}`, { method: "PATCH", body: { ket: document.getElementById("edit-rekap-ket").value.trim(), uang_fisik_laci: parseInt(document.getElementById("edit-rekap-fisik").value, 10) || 0, total_qris_livin: parseInt(document.getElementById("edit-rekap-livin").value, 10) || 0 } });
    document.getElementById("modal-edit-rekap").classList.add("hidden");
    showToast("Rekap diperbarui", "success");
    await muatLaporan();
  } catch (err) { showToast(err.message, "error"); }
});

document.getElementById("btn-batal-edit-beli").addEventListener("click", () => document.getElementById("modal-edit-beli").classList.add("hidden"));
document.getElementById("form-edit-beli").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("edit-beli-id").value;
  try {
    await apiRequest(`/api/beli/${encodeURIComponent(id)}`, { method: "PATCH", body: { ket: document.getElementById("edit-beli-ket").value.trim(), kat: document.getElementById("edit-beli-kat").value, nominal: parseInt(document.getElementById("edit-beli-nom").value, 10) } });
    document.getElementById("modal-edit-beli").classList.add("hidden");
    showToast("Pengeluaran diperbarui", "success");
    await muatLaporan();
  } catch (err) { showToast(err.message, "error"); }
});

pasangEventStruk(() => state);

async function mulai() {
  const sesi = await tungguSesiSiap();
  if (!sesi) { window.location.href = "/login"; return; }
  state.isAdmin = sesi.role === "admin";
  const td = tanggalWibHariIni();
  document.getElementById("lap-dari").value = td;
  document.getElementById("lap-sampai").value = td;
  try { state.profilStruk = await apiRequest("/api/profil-struk"); } catch (err) { console.warn("[report.js] Gagal memuat profil struk:", err.message); }
  await muatLaporan();
}

mulai();
