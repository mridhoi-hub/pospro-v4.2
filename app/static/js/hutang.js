// Pengendali halaman Hutang & Piutang: tab, filter, cicilan, riwayat lunas, edit admin, & CSV.
// Dimuat oleh templates/hutang.html.

import { apiRequest, downloadApiCsv } from "/static/js/api.js";
import { tungguSesiSiap } from "/static/js/auth.js";
import { pasangEventBuktiCicilan, susunBuktiCicilan } from "/static/js/hutang_struk.js";
import { buatKartuCatatan, renderRingkasanBerjalan } from "/static/js/hutang_ui.js";
import { formatRupiah, formatTanggalWib, showConfirmModal, showToast, tanggalWibHariIni } from "/static/js/utils.js";

const state = {
  isAdmin: false,
  tab: "piutang",
  statusFilter: "berjalan",
  q: "",
  piutang: [],
  hutang: [],
  profilStruk: null,
  cicilanTarget: null,
  editTarget: null,
  buktiAktif: { teks: "", trxBukti: null },
};

const el = {
  list: document.getElementById("hp-list"),
  statusBar: document.getElementById("hp-status-bar"),
  cari: document.getElementById("hp-cari"),
  tabPiutang: document.getElementById("tab-piutang"),
  tabHutang: document.getElementById("tab-hutang"),
  tabLunas: document.getElementById("tab-lunas"),
  modalTambah: document.getElementById("modal-tambah-hp"),
  modalCicilan: document.getElementById("modal-cicilan"),
  modalEdit: document.getElementById("modal-edit-hp"),
  modalBukti: document.getElementById("modal-bukti-cicilan"),
  buktiBox: document.getElementById("bukti-box"),
};

function renderTabs() {
  [[el.tabPiutang, "piutang"], [el.tabHutang, "hutang"], [el.tabLunas, "lunas"]].forEach(([btn, key]) => {
    btn.className = state.tab === key
      ? "inline-flex items-center justify-center gap-1.5 py-2 rounded-lg bg-[#C84B24] text-white text-xs font-extrabold shadow-xs transition cursor-pointer"
      : "inline-flex items-center justify-center gap-1.5 py-2 rounded-lg text-[#6B6459] hover:text-[#1C1917] text-xs font-extrabold transition cursor-pointer";
  });
  el.statusBar.innerHTML = "";
  el.statusBar.classList.toggle("hidden", state.tab === "lunas");
  if (state.tab === "lunas") return;

  [["berjalan", "Semua Berjalan"], ["belum_lunas", "Belum Lunas"], ["sebagian", "Sebagian"], ["terlambat", "Terlambat"]].forEach(([key, label]) => {
    const pill = document.createElement("button");
    pill.type = "button";
    pill.className = state.statusFilter === key
      ? "shrink-0 px-3 py-1 rounded-full bg-[#1C1917] text-white text-[11px] font-bold transition cursor-pointer"
      : "shrink-0 px-3 py-1 rounded-full bg-[#F0EEE8] hover:bg-[#E5E1D8] text-[#6B6459] text-[11px] font-bold transition cursor-pointer";
    pill.textContent = label;
    pill.addEventListener("click", () => { state.statusFilter = key; renderTabs(); renderDaftar(); });
    el.statusBar.appendChild(pill);
  });
}

function ambilDataTampil() {
  const kata = state.q.trim().toLowerCase();
  const cocokCari = (it) => !kata || it.nama_pihak.toLowerCase().includes(kata) || it.keterangan.toLowerCase().includes(kata);
  if (state.tab === "lunas") {
    return [
      ...state.piutang.filter((p) => p.status === "lunas").map((p) => ({ ...p, _jenis: "piutang" })),
      ...state.hutang.filter((h) => h.status === "lunas").map((h) => ({ ...h, _jenis: "hutang" })),
    ].filter(cocokCari).sort((a, b) => (b.ts || 0) - (a.ts || 0));
  }
  const sumber = (state.tab === "piutang" ? state.piutang : state.hutang).map((it) => ({ ...it, _jenis: state.tab }));
  return sumber.filter((it) => it.status !== "lunas" && (state.statusFilter === "berjalan" || it.status === state.statusFilter) && cocokCari(it));
}

function tampilkanBuktiTerakhir(jenis, item) {
  if (!item.pembayaran || !item.pembayaran.length) return;
  const terakhir = item.pembayaran[item.pembayaran.length - 1];
  const teks = susunBuktiCicilan(jenis, item, terakhir, state.profilStruk);
  state.buktiAktif = {
    teks,
    trxBukti: {
      waktu: formatTanggalWib(terakhir.tanggal),
      metode: terakhir.metode,
      total: terakhir.nominal,
      bayar: terakhir.nominal,
      kembalian: 0,
      items: [{ ikon: "💵", nama: `${jenis === "hutang" ? "Bayar Hutang" : "Cicilan"} (${item.nama_pihak})`, qty: 1, harga: terakhir.nominal, subtotal: terakhir.nominal, notes: `Sisa ${formatRupiah(item.sisa)}` }],
    },
  };
  el.buktiBox.textContent = teks;
  el.modalBukti.classList.remove("hidden");
}

function renderDaftar() {
  el.list.innerHTML = "";
  const data = ambilDataTampil();
  if (!data.length) {
    const empty = document.createElement("div");
    empty.className = "pos-card p-8 text-center text-xs font-bold text-[#9C9488]";
    empty.textContent = state.tab === "lunas" ? "Belum ada riwayat hutang/piutang yang lunas." : "Tidak ada catatan sesuai filter.";
    el.list.appendChild(empty);
    return;
  }
  const opsi = {
    isAdmin: state.isAdmin,
    onCicilan: bukaModalCicilan,
    onBukti: tampilkanBuktiTerakhir,
    onEdit: bukaModalEdit,
    onDelete: hapusCatatan,
  };
  data.forEach((item) => el.list.appendChild(buatKartuCatatan(item, opsi)));
}

function bukaModalCicilan(jenis, item) {
  state.cicilanTarget = { jenis, item };
  document.getElementById("cicilan-judul").textContent = jenis === "hutang" ? "Bayar Cicilan Hutang" : "Terima Cicilan Piutang";
  document.getElementById("cicilan-info").textContent = `${item.nama_pihak} · Sisa tagihan: ${formatRupiah(item.sisa)}`;
  document.getElementById("cicilan-nominal").value = item.sisa;
  document.getElementById("cicilan-nominal").max = item.sisa;
  document.getElementById("cicilan-tgl").value = tanggalWibHariIni();
  const sel = document.getElementById("cicilan-metode");
  sel.innerHTML = "";
  const opsi = jenis === "hutang"
    ? [["tunai_laci", "Tunai dari Laci Kasir"], ["transfer", "Transfer Bank"], ["qris", "QRIS"]]
    : [["tunai", "Tunai (Masuk Laci)"], ["qris", "QRIS"]];
  opsi.forEach(([val, lbl]) => { const o = document.createElement("option"); o.value = val; o.textContent = lbl; sel.appendChild(o); });
  el.modalCicilan.classList.remove("hidden");
}

function bukaModalEdit(jenis, item) {
  state.editTarget = { jenis, id: item.id };
  document.getElementById("edit-hp-nama").value = item.nama_pihak;
  document.getElementById("edit-hp-nominal").value = item.nominal_awal;
  document.getElementById("edit-hp-tempo").value = item.jatuh_tempo || "";
  document.getElementById("edit-hp-ket").value = item.keterangan || "";
  el.modalEdit.classList.remove("hidden");
}

async function hapusCatatan(jenis, item) {
  const ok = await showConfirmModal("Hapus Catatan", `Hapus catatan ${jenis} "${item.nama_pihak}"?`, "Ya, Hapus");
  if (!ok) return;
  try {
    await apiRequest(`/api/${jenis}/${encodeURIComponent(item.id)}`, { method: "DELETE" });
    showToast("Catatan dihapus", "success");
    await muatSemua();
  } catch (err) { showToast(err.message, "error"); }
}

async function muatSemua() {
  try {
    const [piutang, hutang, ringkasan] = await Promise.all([
      apiRequest("/api/piutang"),
      apiRequest("/api/hutang"),
      apiRequest("/api/hutang/ringkasan"),
    ]);
    state.piutang = piutang;
    state.hutang = hutang;
    renderRingkasanBerjalan(ringkasan);
    renderTabs();
    renderDaftar();
  } catch (err) { showToast(err.message, "error"); }
}

el.tabPiutang.addEventListener("click", () => { state.tab = "piutang"; renderTabs(); renderDaftar(); });
el.tabHutang.addEventListener("click", () => { state.tab = "hutang"; renderTabs(); renderDaftar(); });
el.tabLunas.addEventListener("click", () => { state.tab = "lunas"; renderTabs(); renderDaftar(); });
el.cari.addEventListener("input", (e) => { state.q = e.target.value; renderDaftar(); });

document.getElementById("btn-tambah-hp").addEventListener("click", () => {
  document.getElementById("form-tambah-hp").reset();
  document.getElementById("add-hp-jenis").value = state.tab === "hutang" ? "hutang" : "piutang";
  el.modalTambah.classList.remove("hidden");
});
document.getElementById("btn-batal-tambah-hp").addEventListener("click", () => el.modalTambah.classList.add("hidden"));
document.getElementById("form-tambah-hp").addEventListener("submit", async (e) => {
  e.preventDefault();
  const jenis = document.getElementById("add-hp-jenis").value;
  try {
    await apiRequest(`/api/${jenis}`, {
      method: "POST",
      body: {
        nama_pihak: document.getElementById("add-hp-nama").value.trim(),
        nominal_awal: parseInt(document.getElementById("add-hp-nominal").value, 10),
        jatuh_tempo: document.getElementById("add-hp-tempo").value || null,
        keterangan: document.getElementById("add-hp-ket").value.trim(),
      },
    });
    el.modalTambah.classList.add("hidden");
    state.tab = jenis;
    showToast(`Catatan ${jenis} tersimpan`, "success");
    await muatSemua();
  } catch (err) { showToast(err.message, "error"); }
});

document.getElementById("btn-isi-lunas").addEventListener("click", () => {
  if (state.cicilanTarget) document.getElementById("cicilan-nominal").value = state.cicilanTarget.item.sisa;
});
document.getElementById("btn-batal-cicilan").addEventListener("click", () => el.modalCicilan.classList.add("hidden"));
document.getElementById("form-cicilan").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.cicilanTarget) return;
  const { jenis, item } = state.cicilanTarget;
  try {
    const updated = await apiRequest(`/api/${jenis}/${encodeURIComponent(item.id)}/cicilan`, {
      method: "POST",
      body: {
        nominal: parseInt(document.getElementById("cicilan-nominal").value, 10),
        metode: document.getElementById("cicilan-metode").value,
        tanggal: document.getElementById("cicilan-tgl").value,
      },
    });
    el.modalCicilan.classList.add("hidden");
    showToast(updated.status === "lunas" ? "Tagihan LUNAS!" : "Cicilan tercatat", "success");
    await muatSemua();
    tampilkanBuktiTerakhir(jenis, updated);
  } catch (err) { showToast(err.message, "error"); }
});

document.getElementById("btn-batal-edit-hp").addEventListener("click", () => el.modalEdit.classList.add("hidden"));
document.getElementById("form-edit-hp").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.editTarget) return;
  const { jenis, id } = state.editTarget;
  try {
    await apiRequest(`/api/${jenis}/${encodeURIComponent(id)}`, {
      method: "PATCH",
      body: {
        nama_pihak: document.getElementById("edit-hp-nama").value.trim(),
        nominal_awal: parseInt(document.getElementById("edit-hp-nominal").value, 10),
        jatuh_tempo: document.getElementById("edit-hp-tempo").value || "",
        keterangan: document.getElementById("edit-hp-ket").value.trim(),
      },
    });
    el.modalEdit.classList.add("hidden");
    showToast("Catatan diperbarui", "success");
    await muatSemua();
  } catch (err) { showToast(err.message, "error"); }
});

document.getElementById("btn-export-hp").addEventListener("click", async () => {
  const jenis = state.tab === "hutang" ? "hutang" : "piutang";
  try {
    await downloadApiCsv(`/api/${jenis}/export`, `pospro_${jenis}.csv`);
    showToast(`CSV ${jenis} diunduh`, "success");
  } catch (err) { showToast(err.message, "error"); }
});

pasangEventBuktiCicilan(() => ({ ...state.buktiAktif, profilStruk: state.profilStruk }));

async function mulai() {
  const sesi = await tungguSesiSiap();
  if (!sesi) { window.location.href = "/login"; return; }
  state.isAdmin = sesi.role === "admin";
  try { state.profilStruk = await apiRequest("/api/profil-struk"); } catch (err) { console.warn("[hutang.js] Gagal memuat profil struk:", err.message); }
  await muatSemua();
}

mulai();
