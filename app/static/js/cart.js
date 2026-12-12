// Pengendali halaman keranjang kasir: item +/-, catatan, kp_draft polling 5s & ambil atomik, dan bayar.
// Dimuat oleh templates/kasir.html.

import { apiRequest } from "/static/js/api.js";
import { tungguSesiSiap } from "/static/js/auth.js";
import {
  clearCartStore,
  getActiveDraftId,
  hitungRingkasanCart,
  loadCart,
  saveCart,
  setActiveDraftId,
} from "/static/js/cart_store.js";
import { buatIkon } from "/static/js/icons.js";
import { pasangEventQrisModal, tampilkanModalQris } from "/static/js/qris.js";
import { pasangEventStruk, susunTeksStruk } from "/static/js/struk.js";
import { formatRupiah, showConfirmModal, showToast } from "/static/js/utils.js";

const POLLING_MS = 5000;
const state = { cart: [], drafts: [], metode: "tunai", lastStrukTxt: "", lastTrx: null, profilStruk: null };

const el = {
  holdBar: document.getElementById("hold-bar"),
  holdPills: document.getElementById("hold-pills"),
  cartList: document.getElementById("cart-list"),
  cartBot: document.getElementById("cart-bot"),
  totAmt: document.getElementById("tot-amt"),
  inpBayar: document.getElementById("inp-bayar"),
  kemVal: document.getElementById("kem-val"),
  btnTunai: document.getElementById("btn-metode-tunai"),
  btnQris: document.getElementById("btn-metode-qris"),
  secTunai: document.getElementById("section-tunai"),
  secQris: document.getElementById("section-qris"),
  btnBayarTunai: document.getElementById("btn-bayar-tunai"),
  btnBayarQris: document.getElementById("btn-bayar-qris"),
  modalTahan: document.getElementById("modal-tahan"),
  inpHoldLabel: document.getElementById("input-hold-label"),
  holdPreview: document.getElementById("hold-preview"),
  modalKasbon: document.getElementById("modal-kasbon"),
  formKasbon: document.getElementById("form-kasbon"),
  modalStruk: document.getElementById("modal-struk"),
  strukBox: document.getElementById("struk-box"),
};

function renderHoldBar() {
  el.holdPills.innerHTML = "";
  el.holdBar.classList.toggle("hidden", state.drafts.length === 0);
  state.drafts.forEach((d) => {
    const wrap = document.createElement("div");
    wrap.className = "shrink-0 inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-[#FDE68A] bg-[#FFFBEB] text-xs font-extrabold text-[#B45309]";
    const panggil = document.createElement("button");
    panggil.type = "button";
    panggil.className = "inline-flex items-center gap-1.5 cursor-pointer hover:underline";
    panggil.appendChild(buatIkon("pause", "w-3.5 h-3.5 text-[#D97706]"));
    const lbl = document.createElement("span");
    lbl.textContent = `${d.label} (${d.waktu || "-"})`;
    panggil.appendChild(lbl);
    panggil.addEventListener("click", () => panggilDraftAtomik(d.id));

    const hapus = document.createElement("button");
    hapus.type = "button";
    hapus.title = "Hapus draft";
    hapus.className = "ml-0.5 w-4 h-4 rounded-full hover:bg-[#FEE2E2] text-[#DC2626] flex items-center justify-center transition cursor-pointer";
    hapus.appendChild(buatIkon("x", "w-3 h-3"));
    hapus.addEventListener("click", () => hapusDraft(d));
    wrap.append(panggil, hapus);
    el.holdPills.appendChild(wrap);
  });
}

function buatKartuItem(item, idx) {
  const card = document.createElement("div");
  card.className = "pos-card p-3.5 space-y-2.5";
  const top = document.createElement("div");
  top.className = "flex items-center gap-3";

  const ikon = document.createElement("div");
  ikon.className = "w-11 h-11 rounded-xl bg-[#F7F6F2] border border-[#E5E1D8] flex items-center justify-center text-2xl shrink-0";
  ikon.textContent = item.ikon || "🍽️";

  const info = document.createElement("div");
  info.className = "flex-1 min-w-0";
  const nm = document.createElement("p");
  nm.className = "text-sm font-extrabold text-[#1C1917] truncate";
  nm.textContent = item.nama;
  const sb = document.createElement("p");
  sb.className = "text-xs font-bold text-[#C84B24] font-mono mt-0.5";
  sb.textContent = `${formatRupiah(item.harga)} × ${item.qty} = ${formatRupiah(item.harga * item.qty)}`;
  info.append(nm, sb);

  const qtyWrap = document.createElement("div");
  qtyWrap.className = "inline-flex items-center gap-1 bg-[#F7F6F2] border border-[#E5E1D8] rounded-xl p-1 shrink-0";
  const btnMin = document.createElement("button");
  btnMin.type = "button";
  btnMin.className = "w-7 h-7 rounded-lg bg-white border border-[#E5E1D8] hover:bg-[#FEF2F2] hover:text-[#DC2626] flex items-center justify-center transition cursor-pointer";
  btnMin.appendChild(buatIkon("minus", "w-3.5 h-3.5"));
  btnMin.addEventListener("click", () => ubahQty(idx, -1));

  const qtyLbl = document.createElement("span");
  qtyLbl.className = "w-7 text-center text-sm font-extrabold font-mono text-[#1C1917]";
  qtyLbl.textContent = String(item.qty);

  const btnPlus = document.createElement("button");
  btnPlus.type = "button";
  btnPlus.className = "w-7 h-7 rounded-lg bg-white border border-[#E5E1D8] hover:bg-[#FDF1EC] hover:text-[#C84B24] flex items-center justify-center transition cursor-pointer";
  btnPlus.appendChild(buatIkon("plus", "w-3.5 h-3.5"));
  btnPlus.addEventListener("click", () => ubahQty(idx, 1));
  qtyWrap.append(btnMin, qtyLbl, btnPlus);

  const noteInp = document.createElement("input");
  noteInp.type = "text";
  noteInp.maxLength = 120;
  noteInp.value = item.notes || "";
  noteInp.placeholder = "Catatan item (mis. pedas, tanpa bawang)...";
  noteInp.className = "w-full rounded-xl border border-[#E5E1D8] bg-[#F7F6F2] px-3 py-1.5 text-xs font-medium text-[#1C1917] placeholder:text-[#9C9488]";
  noteInp.addEventListener("input", (e) => {
    state.cart[idx].notes = e.target.value;
    saveCart(state.cart);
  });

  top.append(ikon, info, qtyWrap);
  card.append(top, noteInp);
  return card;
}

function renderCart() {
  el.cartList.innerHTML = "";
  const { total } = hitungRingkasanCart(state.cart);
  el.totAmt.textContent = formatRupiah(total);

  if (!state.cart.length) {
    el.cartBot.classList.add("hidden");
    const empty = document.createElement("div");
    empty.className = "pos-card text-center py-14 px-5 flex flex-col items-center gap-2.5";
    const icWrap = document.createElement("div");
    icWrap.className = "w-12 h-12 rounded-2xl bg-[#F7F6F2] border border-[#E5E1D8] text-[#9C9488] flex items-center justify-center";
    icWrap.appendChild(buatIkon("shopping-cart", "w-6 h-6"));
    const t1 = document.createElement("p");
    t1.className = "text-sm font-extrabold text-[#1C1917]";
    t1.textContent = "Belum ada pesanan di keranjang";
    const t2 = document.createElement("p");
    t2.className = "text-xs text-[#6B6459] max-w-xs";
    t2.textContent = state.drafts.length ? "Tap draft pesanan di atas untuk melanjutkan, atau pilih menu baru." : "Pilih item makanan atau minuman dari halaman Menu terlebih dahulu.";
    const link = document.createElement("a");
    link.href = "/menu";
    link.className = "mt-1 inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#C84B24] hover:bg-[#AE3E1B] text-white text-xs font-extrabold shadow-sm transition";
    link.textContent = "Buka Daftar Menu";
    link.appendChild(buatIkon("arrow-right", "w-3.5 h-3.5"));
    empty.append(icWrap, t1, t2, link);
    el.cartList.appendChild(empty);
    return;
  }

  el.cartBot.classList.remove("hidden");
  state.cart.forEach((item, idx) => el.cartList.appendChild(buatKartuItem(item, idx)));
  hitungKembalian();
}

function ubahQty(idx, delta) {
  state.cart[idx].qty += delta;
  if (state.cart[idx].qty <= 0) state.cart.splice(idx, 1);
  saveCart(state.cart);
  renderCart();
}

function hitungKembalian() {
  const { total } = hitungRingkasanCart(state.cart);
  const bayar = parseInt(el.inpBayar.value, 10) || 0;
  if (!bayar) {
    el.kemVal.textContent = "—";
    el.kemVal.className = "font-extrabold font-mono text-[#15803D]";
    el.btnBayarTunai.disabled = false;
    return;
  }
  const kem = bayar - total;
  el.kemVal.textContent = kem < 0 ? `Kurang ${formatRupiah(-kem)}` : formatRupiah(kem);
  el.kemVal.className = kem < 0 ? "font-extrabold font-mono text-[#DC2626]" : "font-extrabold font-mono text-[#15803D]";
  el.btnBayarTunai.disabled = kem < 0;
}

function pilihMetode(metode) {
  state.metode = metode;
  const isTunai = metode === "tunai";
  el.btnTunai.className = isTunai
    ? "inline-flex items-center justify-center gap-1.5 py-2 rounded-lg bg-[#C84B24] text-white text-xs font-extrabold shadow-xs transition cursor-pointer"
    : "inline-flex items-center justify-center gap-1.5 py-2 rounded-lg text-[#6B6459] hover:text-[#1C1917] text-xs font-extrabold transition cursor-pointer";
  el.btnQris.className = !isTunai
    ? "inline-flex items-center justify-center gap-1.5 py-2 rounded-lg bg-[#C84B24] text-white text-xs font-extrabold shadow-xs transition cursor-pointer"
    : "inline-flex items-center justify-center gap-1.5 py-2 rounded-lg text-[#6B6459] hover:text-[#1C1917] text-xs font-extrabold transition cursor-pointer";
  el.secTunai.classList.toggle("hidden", !isTunai);
  el.secQris.classList.toggle("hidden", isTunai);
}

async function muatDrafts() {
  try {
    state.drafts = await apiRequest("/api/draft");
    renderHoldBar();
  } catch (err) {
    console.warn("[cart.js] Gagal memuat draft:", err.message);
  }
}

async function panggilDraftAtomik(draftId) {
  try {
    const draft = await apiRequest(`/api/draft/${encodeURIComponent(draftId)}/ambil`, { method: "POST" });
    draft.items.forEach((di) => {
      const ex = state.cart.find((c) => c.menu_id === di.menu_id);
      if (ex) {
        ex.qty += di.qty;
        if (!ex.notes && di.notes) ex.notes = di.notes;
      } else {
        state.cart.push({ ...di });
      }
    });
    saveCart(state.cart);
    setActiveDraftId(null);
    await muatDrafts();
    renderCart();
    showToast(`Draft "${draft.label}" dipanggil`, "success");
  } catch (err) {
    showToast(err.message, err.status === 409 ? "warning" : "error");
    await muatDrafts();
  }
}

async function hapusDraft(draft) {
  const ok = await showConfirmModal("Hapus Draft", `Hapus pesanan ditahan "${draft.label}"?`, "Ya, Hapus");
  if (!ok) return;
  try {
    await apiRequest(`/api/draft/${encodeURIComponent(draft.id)}`, { method: "DELETE" });
    showToast("Draft dihapus", "success");
    await muatDrafts();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function simpanTahan() {
  try {
    await apiRequest("/api/draft", {
      method: "POST",
      body: {
        label: el.inpHoldLabel.value.trim(),
        items: state.cart.map((c) => ({ menu_id: c.menu_id, qty: c.qty, notes: c.notes || "" })),
      },
    });
    el.modalTahan.classList.add("hidden");
    state.cart = [];
    clearCartStore();
    renderCart();
    await muatDrafts();
    showToast("Pesanan ditahan ke cloud", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function prosesBayar(metode) {
  const { total } = hitungRingkasanCart(state.cart);
  const bayar = metode === "tunai" ? (parseInt(el.inpBayar.value, 10) || 0) : total;
  if (metode === "tunai" && bayar < total) {
    showToast("Uang bayar kurang dari total tagihan", "warning");
    return;
  }
  try {
    const trx = await apiRequest("/api/jual", {
      method: "POST",
      body: {
        items: state.cart.map((c) => ({ menu_id: c.menu_id, qty: c.qty, notes: c.notes || "" })),
        metode,
        bayar,
        draft_id: getActiveDraftId(),
      },
    });
    state.lastTrx = trx;
    state.lastStrukTxt = susunTeksStruk(trx, state.profilStruk);
    el.strukBox.textContent = state.lastStrukTxt;
    el.modalStruk.classList.remove("hidden");
    state.cart = [];
    el.inpBayar.value = "";
    clearCartStore();
    renderCart();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.getElementById("btn-uang-pas")?.addEventListener("click", () => {
  const { total } = hitungRingkasanCart(state.cart);
  if (total > 0) {
    el.inpBayar.value = String(total);
    hitungKembalian();
  }
});

document.getElementById("btn-buka-tahan").addEventListener("click", () => {
  if (!state.cart.length) return;
  el.inpHoldLabel.value = "";
  el.holdPreview.innerHTML = "";
  state.cart.forEach((c) => {
    const row = document.createElement("div");
    row.textContent = `${c.ikon} ${c.nama} ×${c.qty} — ${formatRupiah(c.harga * c.qty)}`;
    el.holdPreview.appendChild(row);
  });
  el.modalTahan.classList.remove("hidden");
});
document.getElementById("btn-batal-tahan").addEventListener("click", () => el.modalTahan.classList.add("hidden"));
document.getElementById("btn-simpan-tahan").addEventListener("click", simpanTahan);
el.btnTunai.addEventListener("click", () => pilihMetode("tunai"));
el.btnQris.addEventListener("click", () => pilihMetode("qris"));
el.inpBayar.addEventListener("input", hitungKembalian);
el.btnBayarTunai.addEventListener("click", () => prosesBayar("tunai"));
el.btnBayarQris.addEventListener("click", () => {
  const { total } = hitungRingkasanCart(state.cart);
  if (total <= 0) return showToast("Keranjang kosong", "warning");
  tampilkanModalQris({
    nominal: total,
    onConfirm: () => prosesBayar("qris"),
  });
});

pasangEventQrisModal();

document.getElementById("btn-bayar-kasbon").addEventListener("click", () => {
  const { total } = hitungRingkasanCart(state.cart);
  document.getElementById("kasbon-nama").value = "";
  document.getElementById("kasbon-tempo").value = "";
  document.getElementById("kasbon-ket").value = `Belanja POS (${formatRupiah(total)})`;
  el.modalKasbon.classList.remove("hidden");
});
document.getElementById("btn-batal-kasbon").addEventListener("click", () => el.modalKasbon.classList.add("hidden"));
el.formKasbon.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.cart.length) {
    showToast("Keranjang masih kosong", "warning");
    return;
  }
  const namaPihak = document.getElementById("kasbon-nama").value.trim();
  if (!namaPihak) {
    showToast("Nama pelanggan wajib diisi", "warning");
    return;
  }
  const payload = {
    nama_pihak: namaPihak,
    jatuh_tempo: document.getElementById("kasbon-tempo").value || null,
    keterangan: document.getElementById("kasbon-ket").value.trim(),
    items: state.cart.map((c) => ({ menu_id: c.menu_id, qty: c.qty, notes: c.notes || "" })),
    draft_id: getActiveDraftId(),
  };
  try {
    if (typeof window.posproSimpanKasbon === "function") {
      await window.posproSimpanKasbon(payload);
    } else {
      await apiRequest("/api/piutang/kasbon", { method: "POST", body: payload });
    }
    el.modalKasbon.classList.add("hidden");
    el.formKasbon.reset();
    state.cart = [];
    el.inpBayar.value = "";
    clearCartStore();
    renderCart();
    await muatDrafts();
    showToast("Kasbon dicatat ke Piutang", "success");
  } catch (err) {
    showToast(err.message, "error");
  }
});

pasangEventStruk(() => state);

async function mulai() {
  const sesi = await tungguSesiSiap();
  if (!sesi) {
    window.location.href = "/login";
    return;
  }
  state.cart = loadCart();
  renderCart();
  try {
    state.profilStruk = await apiRequest("/api/profil-struk");
  } catch (err) {
    console.warn("[cart.js] Gagal memuat profil struk:", err.message);
  }
  await muatDrafts();
  window.setInterval(muatDrafts, POLLING_MS);
}

mulai();
