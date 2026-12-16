// Pengendali UI halaman login: pilih kasir + PIN pad 4 digit & login/reset admin.
// Dimuat oleh templates/login.html.

import { apiRequest } from "/static/js/api.js";
import { kirimResetPassword, loginAdminEmail, loginKasirPin } from "/static/js/auth.js";
import { showToast } from "/static/js/utils.js";

const state = {
  pin: "",
  sedangProses: false,
  daftarKasirDimuat: false,
  daftarKasirPromise: null,
};

const el = {
  tabKasir: document.getElementById("tab-btn-kasir"),
  tabAdmin: document.getElementById("tab-btn-admin"),
  panelKasir: document.getElementById("panel-kasir"),
  panelAdmin: document.getElementById("panel-admin"),
  selectKasir: document.getElementById("select-kasir"),
  kosongHint: document.getElementById("kasir-kosong-hint"),
  pinDots: document.querySelectorAll("#pin-dots .pin-dot"),
  pinError: document.getElementById("pin-error-msg"),
  formAdmin: document.getElementById("form-admin-login"),
  adminEmail: document.getElementById("admin-email"),
  adminPassword: document.getElementById("admin-password"),
  adminError: document.getElementById("admin-error-msg"),
  adminInfo: document.getElementById("admin-info-msg"),
  btnLupaPassword: document.getElementById("btn-lupa-password"),
};

function pilihTab(mode) {
  const isKasir = mode === "kasir";
  el.panelKasir.classList.toggle("hidden", !isKasir);
  el.panelAdmin.classList.toggle("hidden", isKasir);

  el.tabKasir.className = isKasir
    ? "inline-flex items-center justify-center gap-1.5 py-2.5 rounded-lg text-xs sm:text-sm font-extrabold bg-white text-[#C84B24] shadow-sm transition cursor-pointer"
    : "inline-flex items-center justify-center gap-1.5 py-2.5 rounded-lg text-xs sm:text-sm font-bold text-[#6B6459] hover:text-[#1C1917] transition cursor-pointer";
  el.tabAdmin.className = !isKasir
    ? "inline-flex items-center justify-center gap-1.5 py-2.5 rounded-lg text-xs sm:text-sm font-extrabold bg-white text-[#C84B24] shadow-sm transition cursor-pointer"
    : "inline-flex items-center justify-center gap-1.5 py-2.5 rounded-lg text-xs sm:text-sm font-bold text-[#6B6459] hover:text-[#1C1917] transition cursor-pointer";
}

function renderPinDots() {
  el.pinDots.forEach((dot, idx) => {
    dot.classList.toggle("terisi", idx < state.pin.length);
  });
}

function tampilkanErrorPin(pesan) {
  el.pinError.textContent = pesan || "";
  el.pinError.classList.toggle("hidden", !pesan);
}

async function muatDaftarKasir() {
  if (state.daftarKasirDimuat) return;
  if (state.daftarKasirPromise) return state.daftarKasirPromise;

  state.daftarKasirPromise = (async () => {
    try {
      const daftar = await apiRequest("/auth/kasir-options", { pakaiAuth: false });
      el.selectKasir.innerHTML = "";

      if (!daftar.length) {
        const opt = document.createElement("option");
        opt.value = "";
        opt.textContent = "-- Belum ada kasir aktif --";
        el.selectKasir.appendChild(opt);
        el.kosongHint.classList.remove("hidden");
        state.daftarKasirDimuat = true;
        return;
      }

      el.kosongHint.classList.add("hidden");
      const placeholder = document.createElement("option");
      placeholder.value = "";
      placeholder.textContent = "-- Pilih nama kasir --";
      el.selectKasir.appendChild(placeholder);

      daftar.forEach((kasir) => {
        const opt = document.createElement("option");
        opt.value = kasir.id;
        opt.textContent = kasir.nama;
        el.selectKasir.appendChild(opt);
      });
      state.daftarKasirDimuat = true;
    } catch (err) {
      showToast(`Gagal memuat kasir: ${err.message}`, "error");
    } finally {
      state.daftarKasirPromise = null;
    }
  })();
  return state.daftarKasirPromise;
}

async function kirimPinJikaLengkap() {
  if (state.pin.length !== 4 || state.sedangProses) return;
  const userId = el.selectKasir.value;
  if (!userId) {
    tampilkanErrorPin("Pilih nama kasir terlebih dahulu.");
    state.pin = "";
    renderPinDots();
    return;
  }

  state.sedangProses = true;
  tampilkanErrorPin("");
  try {
    const sesi = await loginKasirPin(userId, state.pin);
    showToast(`Selamat bertugas, ${sesi.nama}!`, "success");
    window.location.href = "/menu";
  } catch (err) {
    el.pinError.className = "text-center text-xs font-semibold text-red-600 mt-1";
    tampilkanErrorPin(err.message);
  } finally {
    state.pin = "";
    renderPinDots();
    state.sedangProses = false;
  }
}

function pasangEventPinPad() {
  document.querySelectorAll("[data-pin-digit]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (state.sedangProses || state.pin.length >= 4) return;
      state.pin += btn.getAttribute("data-pin-digit") || "";
      renderPinDots();
      kirimPinJikaLengkap();
    });
  });

  document.getElementById("btn-pin-backspace")?.addEventListener("click", () => {
    if (state.sedangProses) return;
    state.pin = state.pin.slice(0, -1);
    renderPinDots();
  });

  document.getElementById("btn-pin-clear")?.addEventListener("click", () => {
    if (state.sedangProses) return;
    state.pin = "";
    tampilkanErrorPin("");
    renderPinDots();
  });
}

function pasangEventAdmin() {
  el.formAdmin.addEventListener("submit", async (event) => {
    event.preventDefault();
    el.adminError.classList.add("hidden");
    el.adminInfo.classList.add("hidden");

    try {
      await loginAdminEmail(el.adminEmail.value, el.adminPassword.value);
      showToast("Berhasil masuk sebagai Admin", "success");
      window.location.href = "/menu";
    } catch (err) {
      el.adminError.textContent = err.message;
      el.adminError.classList.remove("hidden");
    }
  });

  el.btnLupaPassword.addEventListener("click", async () => {
    el.adminError.classList.add("hidden");
    el.adminInfo.classList.add("hidden");
    const email = el.adminEmail.value.trim();
    if (!email) {
      el.adminError.textContent = "Isi kolom Email Admin terlebih dahulu untuk kirim link reset.";
      el.adminError.classList.remove("hidden");
      return;
    }
    try {
      await kirimResetPassword(email);
      el.adminInfo.textContent = `Link reset password telah dikirim ke ${email}.`;
      el.adminInfo.classList.remove("hidden");
    } catch (err) {
      el.adminError.textContent = err.message;
      el.adminError.classList.remove("hidden");
    }
  });
}

el.tabKasir.addEventListener("click", () => {
  pilihTab("kasir");
  muatDaftarKasir();
});
el.tabAdmin.addEventListener("click", () => pilihTab("admin"));
el.selectKasir.addEventListener("focus", muatDaftarKasir);
pasangEventPinPad();
pasangEventAdmin();
