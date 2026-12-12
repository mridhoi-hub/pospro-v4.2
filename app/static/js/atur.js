// Pengendali halaman Atur (khusus admin): profil warung, modal mati, struk, Bluetooth universal, & menu.
// Dimuat oleh templates/atur.html.

import { apiRequest } from "/static/js/api.js";
import { tungguSesiSiap } from "/static/js/auth.js";
import { bukaEmojiPicker, pasangEmojiPicker, renderKategoriKelola, renderMenuKelola } from "/static/js/atur_menu.js";
import { connectBT, disconnectBT, testPrintBT } from "/static/js/printer.js";
import { kolomStruk, susunTeksStruk } from "/static/js/struk.js";
import { showToast } from "/static/js/utils.js";

const state = {
  profil: {
    nama: "POSPro Warung", alamat: "", ucapan: "Terima kasih!", modal: 0,
    logo: "", subheader: "", footer: "", print_lebar: "58", print_font: "medium",
    print_waktu: true, print_metode: true, print_notes: true,
    print_kasir: true, print_autocut: true, print_feed: 3, print_ble_mode: "universal",
  },
  bundle: { kategori: [], menu: [] },
};

const CONTOH_TRX = {
  id: "TRX00128",
  waktu: "13/12/2026 01:07",
  pencatat: "Budi",
  total: 35000,
  bayar: 50000,
  kembalian: 15000,
  metode: "tunai",
  items: [
    { ikon: "🍜", nama: "Mie Ayam Bakso Spesial", qty: 2, harga: 15000, subtotal: 30000, notes: "Pedas, tanpa sawi" },
    { ikon: "🧋", nama: "Es Teh Manis", qty: 1, harga: 5000, subtotal: 5000, notes: "" },
  ],
};

function bacaFormProfil() {
  return {
    ...state.profil,
    nama: document.getElementById("s-nama").value.trim() || "POSPro Warung",
    alamat: document.getElementById("s-alamat").value.trim(),
    ucapan: document.getElementById("s-ucapan").value.trim() || "Terima kasih!",
    modal: parseInt(document.getElementById("s-modal").value, 10) || 0,
    logo: document.getElementById("s-logo").value.trim(),
    subheader: document.getElementById("s-subheader").value.trim(),
    footer: document.getElementById("s-footer").value.trim(),
    print_waktu: document.getElementById("p-show-waktu").checked,
    print_kasir: document.getElementById("p-show-kasir").checked,
    print_metode: document.getElementById("p-show-metode").checked,
    print_notes: document.getElementById("p-show-notes").checked,
    print_autocut: document.getElementById("p-autocut").checked,
    print_feed: parseInt(document.getElementById("p-feed").value, 10) || 3,
  };
}

function renderTombolPrintOpt() {
  const { print_lebar: lebar, print_font: font, print_ble_mode: bleMode } = state.profil;
  ["58", "80"].forEach((w) => {
    const b = document.getElementById(`p-opt-${w}`);
    b.className = lebar === w
      ? "py-2 rounded-xl border border-[#C84B24] bg-[#C84B24] text-white text-xs font-extrabold cursor-pointer transition"
      : "py-2 rounded-xl border border-[#E5E1D8] bg-[#F0EEE8] text-[#6B6459] text-xs font-extrabold cursor-pointer transition";
  });
  ["small", "medium", "large"].forEach((f) => {
    const b = document.getElementById(`p-font-${f}`);
    b.className = font === f
      ? "py-2 rounded-xl border border-[#C84B24] bg-[#C84B24] text-white text-xs font-extrabold cursor-pointer transition"
      : "py-2 rounded-xl border border-[#E5E1D8] bg-[#F0EEE8] text-[#6B6459] text-xs font-extrabold cursor-pointer transition";
  });
  ["universal", "fast"].forEach((m) => {
    const b = document.getElementById(`p-ble-${m}`);
    if (!b) return;
    b.className = bleMode === m
      ? "py-2 rounded-xl border border-[#C84B24] bg-[#C84B24] text-white text-xs font-extrabold cursor-pointer transition"
      : "py-2 rounded-xl border border-[#E5E1D8] bg-[#F0EEE8] text-[#6B6459] text-xs font-extrabold cursor-pointer transition";
  });
}

function renderPreviewStruk() {
  const p = bacaFormProfil();
  const box = document.getElementById("print-preview-box");
  const badge = document.getElementById("preview-lebar-badge");
  const cols = kolomStruk(p);
  if (badge) badge.textContent = `${p.print_lebar}mm · ${cols} kolom`;
  box.style.fontSize = p.print_font === "small" ? "10px" : p.print_font === "large" ? "12.5px" : "11px";
  box.textContent = susunTeksStruk(CONTOH_TRX, p);
}

function isiFormProfil(p) {
  state.profil = { ...state.profil, ...p };
  document.getElementById("s-nama").value = state.profil.nama;
  document.getElementById("s-alamat").value = state.profil.alamat;
  document.getElementById("s-ucapan").value = state.profil.ucapan;
  document.getElementById("s-modal").value = state.profil.modal;
  document.getElementById("s-logo").value = state.profil.logo;
  document.getElementById("s-subheader").value = state.profil.subheader;
  document.getElementById("s-footer").value = state.profil.footer;
  document.getElementById("p-show-waktu").checked = state.profil.print_waktu !== false;
  document.getElementById("p-show-kasir").checked = state.profil.print_kasir !== false;
  document.getElementById("p-show-metode").checked = state.profil.print_metode !== false;
  document.getElementById("p-show-notes").checked = state.profil.print_notes !== false;
  document.getElementById("p-autocut").checked = state.profil.print_autocut !== false;
  document.getElementById("p-feed").value = String(state.profil.print_feed || 3);
  renderTombolPrintOpt();
  renderPreviewStruk();
}

async function muatMenuBundle() {
  state.bundle = await apiRequest("/api/menu");
  renderKategoriKelola(state.bundle, muatMenuBundle);
  renderMenuKelola(state.bundle, bukaEditMenu, muatMenuBundle);
}

function bukaEditMenu(m) {
  document.getElementById("edit-menu-id").value = m.id;
  document.getElementById("edit-menu-ikon").value = m.ikon || "🍽️";
  document.getElementById("btn-edit-ikon").textContent = m.ikon || "🍽️";
  document.getElementById("edit-menu-nama").value = m.nama;
  document.getElementById("edit-menu-harga").value = m.harga;
  document.getElementById("edit-menu-kat").value = m.kat;
  document.getElementById("modal-edit-menu").classList.remove("hidden");
}

document.querySelectorAll("[data-lebar]").forEach((b) => {
  b.addEventListener("click", () => { state.profil.print_lebar = b.dataset.lebar; renderTombolPrintOpt(); renderPreviewStruk(); });
});
document.querySelectorAll("[data-font]").forEach((b) => {
  b.addEventListener("click", () => { state.profil.print_font = b.dataset.font; renderTombolPrintOpt(); renderPreviewStruk(); });
});
document.querySelectorAll("[data-ble-mode]").forEach((b) => {
  b.addEventListener("click", () => { state.profil.print_ble_mode = b.dataset.bleMode; renderTombolPrintOpt(); });
});
[
  "s-nama", "s-alamat", "s-ucapan", "s-logo", "s-subheader", "s-footer",
  "p-show-waktu", "p-show-kasir", "p-show-metode", "p-show-notes", "p-autocut", "p-feed",
].forEach((id) => {
  const node = document.getElementById(id);
  if (!node) return;
  node.addEventListener("input", renderPreviewStruk);
  node.addEventListener("change", renderPreviewStruk);
});

document.getElementById("form-profil").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const saved = await apiRequest("/api/atur/profil", { method: "PUT", body: bacaFormProfil() });
    isiFormProfil(saved);
    showToast("Pengaturan warung & struk tersimpan", "success");
  } catch (err) { showToast(err.message, "error"); }
});

document.getElementById("btConnBtn").addEventListener("click", (e) => {
  if (e.target.textContent.trim() === "PUTUS") disconnectBT();
  else connectBT();
});
document.getElementById("btTestBtn")?.addEventListener("click", () => {
  testPrintBT(bacaFormProfil());
});

document.getElementById("form-tambah-kat").addEventListener("submit", async (e) => {
  e.preventDefault();
  const nama = document.getElementById("inp-kat-baru").value.trim();
  try {
    await apiRequest("/api/kategori", { method: "POST", body: { nama } });
    document.getElementById("inp-kat-baru").value = "";
    showToast("Kategori ditambahkan", "success");
    await muatMenuBundle();
  } catch (err) { showToast(err.message, "error"); }
});

document.getElementById("btn-pilih-ikon").addEventListener("click", () => {
  bukaEmojiPicker((em) => {
    document.getElementById("add-menu-ikon").value = em;
    document.getElementById("btn-pilih-ikon").textContent = em;
  });
});
document.getElementById("btn-edit-ikon").addEventListener("click", () => {
  bukaEmojiPicker((em) => {
    document.getElementById("edit-menu-ikon").value = em;
    document.getElementById("btn-edit-ikon").textContent = em;
  });
});

document.getElementById("form-tambah-menu").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await apiRequest("/api/menu", {
      method: "POST",
      body: {
        ikon: document.getElementById("add-menu-ikon").value,
        nama: document.getElementById("add-menu-nama").value.trim(),
        harga: parseInt(document.getElementById("add-menu-harga").value, 10),
        kat: document.getElementById("add-menu-kat").value,
      },
    });
    document.getElementById("form-tambah-menu").reset();
    document.getElementById("add-menu-ikon").value = "🍽️";
    document.getElementById("btn-pilih-ikon").textContent = "🍽️";
    showToast("Menu ditambahkan", "success");
    await muatMenuBundle();
  } catch (err) { showToast(err.message, "error"); }
});

document.getElementById("btn-batal-edit-menu").addEventListener("click", () => document.getElementById("modal-edit-menu").classList.add("hidden"));
document.getElementById("form-edit-menu").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("edit-menu-id").value;
  try {
    await apiRequest(`/api/menu/${encodeURIComponent(id)}`, {
      method: "PATCH",
      body: {
        ikon: document.getElementById("edit-menu-ikon").value,
        nama: document.getElementById("edit-menu-nama").value.trim(),
        harga: parseInt(document.getElementById("edit-menu-harga").value, 10),
        kat: document.getElementById("edit-menu-kat").value,
      },
    });
    document.getElementById("modal-edit-menu").classList.add("hidden");
    showToast("Menu diperbarui", "success");
    await muatMenuBundle();
  } catch (err) { showToast(err.message, "error"); }
});

pasangEmojiPicker();

async function mulai() {
  const sesi = await tungguSesiSiap();
  if (!sesi) { window.location.href = "/login"; return; }
  if (sesi.role !== "admin") { window.location.href = "/menu"; return; }
  try {
    const [profil] = await Promise.all([apiRequest("/api/atur/profil"), muatMenuBundle()]);
    isiFormProfil(profil);
  } catch (err) { showToast(err.message, "error"); }
}

mulai();
