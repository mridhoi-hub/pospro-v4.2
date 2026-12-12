// Pengendali kalkulator manual (angka di layar * 1000 = Rupiah) dan pembayaran Tunai/QRIS.
// Dimuat oleh templates/manual.html.

import { apiRequest } from "/static/js/api.js";
import { tungguSesiSiap } from "/static/js/auth.js";
import { buatIkon } from "/static/js/icons.js";
import { pasangEventQrisModal, tampilkanModalQris } from "/static/js/qris.js";
import { pasangEventStruk, susunTeksStruk } from "/static/js/struk.js";
import { formatRupiah, showToast } from "/static/js/utils.js";

const state = {
  layar: "0",
  items: [],
  lastStrukTxt: "",
  lastTrx: null,
  profilStruk: null,
};

const el = {
  raw: document.getElementById("man-display-raw"),
  rp: document.getElementById("man-display-rp"),
  desc: document.getElementById("man-desc"),
  cart: document.getElementById("man-cart"),
  cartItems: document.getElementById("man-cart-items"),
  cartTotal: document.getElementById("man-cart-total"),
  modalTunai: document.getElementById("modal-man-tunai"),
  tunaiKet: document.getElementById("man-tunai-ket"),
  tunaiTotal: document.getElementById("man-tunai-total"),
  inpBayar: document.getElementById("man-inp-bayar"),
  kembalian: document.getElementById("man-kembalian"),
  btnKonfTunai: document.getElementById("btn-man-konfirmasi-tunai"),
  modalStruk: document.getElementById("modal-struk"),
  strukBox: document.getElementById("struk-box"),
};

function angkaLayarKeRupiah(teks) {
  const num = Number(teks);
  if (!Number.isFinite(num) || num < 0) return 0;
  return Math.round(num * 1000);
}

function renderDisplay() {
  const rp = angkaLayarKeRupiah(state.layar);
  el.raw.textContent = `Layar: ${state.layar} (× 1.000)`;
  el.rp.textContent = formatRupiah(rp);
}

function renderCart() {
  el.cartItems.innerHTML = "";
  el.cart.classList.toggle("hidden", state.items.length === 0);
  if (!state.items.length) return;

  let total = 0;
  state.items.forEach((it, idx) => {
    const rp = angkaLayarKeRupiah(it.angka_layar);
    total += rp;
    const row = document.createElement("div");
    row.className = "py-2 flex items-center justify-between gap-2 text-xs";

    const nm = document.createElement("span");
    nm.className = "font-semibold text-[#6B6459] truncate flex-1";
    nm.textContent = it.keterangan;

    const nom = document.createElement("span");
    nom.className = "font-extrabold font-mono text-[#1C1917]";
    nom.textContent = formatRupiah(rp);

    const del = document.createElement("button");
    del.type = "button";
    del.title = "Hapus item";
    del.className = "w-6 h-6 rounded-lg hover:bg-[#FEF2F2] text-[#DC2626] flex items-center justify-center transition cursor-pointer";
    del.appendChild(buatIkon("x", "w-3.5 h-3.5"));
    del.addEventListener("click", () => {
      state.items.splice(idx, 1);
      renderCart();
    });

    row.append(nm, nom, del);
    el.cartItems.appendChild(row);
  });
  el.cartTotal.textContent = formatRupiah(total);
}

function daftarItemUntukCheckout() {
  if (state.items.length) return state.items;
  const rp = angkaLayarKeRupiah(state.layar);
  if (rp <= 0) return [];
  return [{ keterangan: el.desc.value.trim() || "Transaksi Manual", angka_layar: state.layar }];
}

function totalTagihan() {
  return daftarItemUntukCheckout().reduce((s, it) => s + angkaLayarKeRupiah(it.angka_layar), 0);
}

function tekanDigit(d) {
  if (d === ".") {
    if (state.layar.includes(".")) return;
    state.layar += ".";
  } else if (state.layar === "0") {
    state.layar = d;
  } else if (state.layar.length < 10) {
    state.layar += d;
  }
  renderDisplay();
}

function hitungKembalianTunai() {
  const tot = totalTagihan();
  const bayar = parseInt(el.inpBayar.value, 10) || 0;
  if (!bayar) {
    el.kembalian.textContent = "—";
    el.btnKonfTunai.disabled = false;
    return;
  }
  const kem = bayar - tot;
  el.kembalian.textContent = kem < 0 ? `Kurang ${formatRupiah(-kem)}` : formatRupiah(kem);
  el.btnKonfTunai.disabled = kem < 0;
}

async function kirimTransaksiManual(metode, bayar = 0) {
  const items = daftarItemUntukCheckout();
  if (!items.length) {
    showToast("Masukkan nominal terlebih dahulu", "warning");
    return;
  }
  try {
    const trx = await apiRequest("/api/manual/jual", {
      method: "POST",
      body: { items, metode, bayar },
    });
    state.lastTrx = trx;
    state.lastStrukTxt = susunTeksStruk(trx, state.profilStruk);
    el.strukBox.textContent = state.lastStrukTxt;
    el.modalTunai.classList.add("hidden");
    el.modalStruk.classList.remove("hidden");
    state.items = [];
    state.layar = "0";
    el.desc.value = "";
    renderDisplay();
    renderCart();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.querySelectorAll("[data-numpad]").forEach((btn) => {
  btn.addEventListener("click", () => tekanDigit(btn.getAttribute("data-numpad") || ""));
});
document.getElementById("btn-np-del").addEventListener("click", () => {
  state.layar = state.layar.slice(0, -1) || "0";
  renderDisplay();
});
document.getElementById("btn-np-clear").addEventListener("click", () => {
  state.layar = "0";
  renderDisplay();
});
document.getElementById("btn-np-add").addEventListener("click", () => {
  if (angkaLayarKeRupiah(state.layar) <= 0) {
    showToast("Masukkan nominal dulu", "warning");
    return;
  }
  state.items.push({ keterangan: el.desc.value.trim() || "Item Manual", angka_layar: state.layar });
  state.layar = "0";
  el.desc.value = "";
  renderDisplay();
  renderCart();
});

document.getElementById("btn-man-tunai").addEventListener("click", () => {
  const tot = totalTagihan();
  if (tot <= 0) return showToast("Masukkan nominal dulu", "warning");
  el.tunaiKet.textContent = daftarItemUntukCheckout().map((i) => i.keterangan).join(", ");
  el.tunaiTotal.textContent = formatRupiah(tot);
  el.inpBayar.value = "";
  el.kembalian.textContent = "—";
  el.modalTunai.classList.remove("hidden");
  el.inpBayar.focus();
});

el.inpBayar.addEventListener("input", hitungKembalianTunai);
document.getElementById("btn-man-batal-tunai").addEventListener("click", () => el.modalTunai.classList.add("hidden"));
el.btnKonfTunai.addEventListener("click", () => {
  const bayar = parseInt(el.inpBayar.value, 10) || 0;
  kirimTransaksiManual("tunai-manual", bayar);
});

document.getElementById("btn-man-qris").addEventListener("click", () => {
  const tot = totalTagihan();
  if (tot <= 0) return showToast("Masukkan nominal dulu", "warning");
  tampilkanModalQris({
    nominal: tot,
    onConfirm: () => kirimTransaksiManual("qris-manual", tot),
  });
});

pasangEventQrisModal();
pasangEventStruk(() => state);

async function mulai() {
  const sesi = await tungguSesiSiap();
  if (!sesi) {
    window.location.href = "/login";
    return;
  }
  renderDisplay();
  try {
    state.profilStruk = await apiRequest("/api/profil-struk");
  } catch (err) {
    console.warn("[calculator.js] Gagal memuat profil struk:", err.message);
  }
}

mulai();
