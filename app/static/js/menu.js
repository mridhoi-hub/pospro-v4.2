// Pengendali halaman grid menu: filter kategori, pencarian, polling 5 detik, dan tambah ke keranjang.
// Dimuat oleh templates/menu.html.

import { apiRequest } from "/static/js/api.js";
import { tungguSesiSiap } from "/static/js/auth.js";
import { hitungRingkasanCart, loadCart, tambahKeCart } from "/static/js/cart_store.js";
import { buatIkon } from "/static/js/icons.js";
import { formatRupiah, showToast } from "/static/js/utils.js";

const POLLING_MS = 5000;

const state = {
  kategori: [],
  menu: [],
  activeCat: "Semua",
  search: "",
  timerId: null,
};

const el = {
  catScroll: document.getElementById("cat-scroll"),
  searchInput: document.getElementById("input-cari-menu"),
  menuGrid: document.getElementById("menu-grid"),
  fab: document.getElementById("fab-keranjang"),
  fabQty: document.getElementById("fab-qty-badge"),
  fabTotal: document.getElementById("fab-total-label"),
};

function renderKategori() {
  el.catScroll.innerHTML = "";
  const daftar = ["Semua", ...state.kategori];
  daftar.forEach((kat) => {
    const btn = document.createElement("button");
    btn.type = "button";
    const aktif = state.activeCat === kat;
    btn.className = aktif
      ? "shrink-0 px-4 py-1.5 rounded-full text-xs font-extrabold border border-[#C84B24] bg-[#C84B24] text-white shadow-sm transition cursor-pointer"
      : "shrink-0 px-4 py-1.5 rounded-full text-xs font-bold border border-[#E5E1D8] bg-white text-[#6B6459] hover:bg-[#F0EEE8] hover:text-[#1C1917] transition cursor-pointer";
    btn.textContent = kat;
    btn.addEventListener("click", () => {
      state.activeCat = kat;
      renderKategori();
      renderMenuGrid();
    });
    el.catScroll.appendChild(btn);
  });
}

function updateFab() {
  const cart = loadCart();
  const { qty, total } = hitungRingkasanCart(cart);
  el.fabQty.textContent = String(qty);
  el.fabTotal.textContent = formatRupiah(total);
  el.fab.classList.toggle("hidden", qty === 0);
}

function renderMenuGrid() {
  el.menuGrid.innerHTML = "";
  const cart = loadCart();
  const q = state.search.trim().toLowerCase();

  const filtered = state.menu.filter((item) => {
    const cocokKat = state.activeCat === "Semua" || item.kat === state.activeCat;
    const cocokCari = !q || item.nama.toLowerCase().includes(q);
    return cocokKat && cocokCari;
  });

  if (!filtered.length) {
    const kosong = document.createElement("div");
    kosong.className = "col-span-full pos-card text-center py-12 px-4 flex flex-col items-center gap-2";
    const icWrap = document.createElement("div");
    icWrap.className = "w-10 h-10 rounded-full bg-[#F7F6F2] border border-[#E5E1D8] text-[#9C9488] flex items-center justify-center";
    icWrap.appendChild(buatIkon("utensils", "w-5 h-5"));
    const txt = document.createElement("p");
    txt.className = "text-xs font-bold text-[#6B6459]";
    txt.textContent = state.menu.length ? "Tidak ada menu yang cocok dengan pencarian." : "Belum ada menu. Admin dapat menambah menu di halaman Atur.";
    kosong.append(icWrap, txt);
    el.menuGrid.appendChild(kosong);
    return;
  }

  filtered.forEach((m) => {
    const inCart = cart.find((c) => c.menu_id === m.id);
    const qty = inCart ? inCart.qty : 0;

    const card = document.createElement("button");
    card.type = "button";
    card.className = qty > 0
      ? "group relative rounded-2xl border-2 border-[#C84B24] bg-[#FDF1EC]/75 p-3.5 min-h-[132px] flex flex-col items-center justify-center gap-1.5 text-center shadow-[0_2px_10px_rgba(200,75,36,0.12)] transition active:scale-[0.97] cursor-pointer"
      : "group relative rounded-2xl border border-[#E5E1D8] bg-white hover:border-[#C84B24]/50 hover:shadow-[0_4px_14px_rgba(28,25,23,0.06)] p-3.5 min-h-[132px] flex flex-col items-center justify-center gap-1.5 text-center shadow-[0_1px_2px_rgba(28,25,23,0.04)] transition active:scale-[0.97] cursor-pointer";

    if (qty > 0) {
      const bdg = document.createElement("span");
      bdg.className = "absolute top-2.5 right-2.5 min-w-[22px] h-[22px] px-1.5 rounded-full bg-[#C84B24] text-white text-[11px] font-extrabold flex items-center justify-center shadow-sm";
      bdg.textContent = String(qty);
      card.appendChild(bdg);
    }

    const ikonWrap = document.createElement("div");
    ikonWrap.className = qty > 0
      ? "w-12 h-12 rounded-2xl bg-white border border-[#F5CFC1] flex items-center justify-center text-2xl leading-none shadow-xs"
      : "w-12 h-12 rounded-2xl bg-[#F7F6F2] group-hover:bg-[#FDF1EC] border border-[#E5E1D8]/70 flex items-center justify-center text-2xl leading-none transition";
    ikonWrap.textContent = m.ikon || "🍽️";

    const katEl = document.createElement("div");
    katEl.className = "text-[10px] font-bold uppercase tracking-wider text-[#9C9488] mt-0.5";
    katEl.textContent = m.kat;

    const namaEl = document.createElement("div");
    namaEl.className = "text-xs sm:text-[13px] font-extrabold text-[#1C1917] leading-snug line-clamp-2";
    namaEl.textContent = m.nama;

    const hargaEl = document.createElement("div");
    hargaEl.className = "text-xs font-extrabold text-[#C84B24] font-mono";
    hargaEl.textContent = formatRupiah(m.harga);

    card.append(ikonWrap, katEl, namaEl, hargaEl);
    card.addEventListener("click", () => {
      tambahKeCart(m);
      renderMenuGrid();
      updateFab();
      showToast(`+ ${m.nama}`, "success");
    });
    el.menuGrid.appendChild(card);
  });
}

async function muatMenu() {
  try {
    const bundle = await apiRequest("/api/menu?hanya_aktif=true");
    state.kategori = Array.isArray(bundle.kategori) ? bundle.kategori : [];
    state.menu = Array.isArray(bundle.menu) ? bundle.menu : [];
    renderKategori();
    renderMenuGrid();
  } catch (err) {
    console.warn("[menu.js] Gagal memuat menu:", err.message);
  }
}

el.searchInput.addEventListener("input", (e) => {
  state.search = e.target.value;
  renderMenuGrid();
});

async function mulai() {
  const sesi = await tungguSesiSiap();
  if (!sesi) {
    window.location.href = "/login";
    return;
  }
  updateFab();
  await muatMenu();
  state.timerId = window.setInterval(muatMenu, POLLING_MS);
}

mulai();
