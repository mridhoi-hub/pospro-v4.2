// Inisialisasi Firebase Auth JS SDK, manajemen sesi login, dan guard tampilan header/tab.
// Diimpor oleh base.html, login_page.js, dan users.js.

import { initializeApp, getApps } from "https://www.gstatic.com/firebasejs/11.1.0/firebase-app.js";
import {
  getAuth,
  onAuthStateChanged,
  sendPasswordResetEmail,
  signInWithCustomToken,
  signInWithEmailAndPassword,
  signOut,
} from "https://www.gstatic.com/firebasejs/11.1.0/firebase-auth.js";

import { apiRequest, daftarkanPenyediaToken } from "/static/js/api.js";
import { showToast } from "/static/js/utils.js";

let firebaseAuth = null;
let sesiSiapResolve = null;
const sesiSiapPromise = new Promise((resolve) => {
  sesiSiapResolve = resolve;
});
let sesiSaatIni = null;

function pastikanFirebaseAuth() {
  if (firebaseAuth) return firebaseAuth;
  const cfg = window.__FIREBASE_CONFIG__ || {};
  if (!cfg.apiKey || !cfg.projectId) {
    throw new Error("[auth.js] Konfigurasi Firebase Web di .env belum lengkap.");
  }
  const app = getApps().length ? getApps()[0] : initializeApp(cfg);
  firebaseAuth = getAuth(app);
  return firebaseAuth;
}

daftarkanPenyediaToken(async () => {
  if (!firebaseAuth || !firebaseAuth.currentUser) return null;
  return firebaseAuth.currentUser.getIdToken();
});

function perbaruiHeaderDanNavigasi(userSession) {
  const namaEl = document.getElementById("header-user-nama");
  const roleEl = document.getElementById("header-user-role");
  if (namaEl && roleEl) {
    namaEl.textContent = userSession ? userSession.nama : "Belum masuk";
    roleEl.textContent = userSession ? userSession.role.toUpperCase() : "-";
  }

  const isAdmin = Boolean(userSession && userSession.role === "admin");
  document.querySelectorAll('[data-admin-only="true"]').forEach((el) => {
    el.classList.toggle("hidden", !isAdmin);
  });
}

async function muatSesiDariBackend(fbUser) {
  if (!fbUser) {
    sesiSaatIni = null;
    perbaruiHeaderDanNavigasi(null);
    return null;
  }
  try {
    sesiSaatIni = await apiRequest("/auth/me");
    perbaruiHeaderDanNavigasi(sesiSaatIni);
    return sesiSaatIni;
  } catch (err) {
    console.warn("[auth.js] Gagal memverifikasi sesi di backend:", err.message);
    sesiSaatIni = null;
    perbaruiHeaderDanNavigasi(null);
    return null;
  }
}

export async function tungguSesiSiap() {
  return sesiSiapPromise;
}

export async function loginAdminEmail(email, password) {
  const auth = pastikanFirebaseAuth();
  const cred = await signInWithEmailAndPassword(auth, email.trim(), password);
  await cred.user.getIdToken(true);
  const sesi = await apiRequest("/auth/me");
  if (sesi.role !== "admin") {
    await signOut(auth);
    throw new Error("Akun ini tidak memiliki role admin.");
  }
  sesiSaatIni = sesi;
  return sesi;
}

export async function kirimResetPassword(email) {
  const auth = pastikanFirebaseAuth();
  await sendPasswordResetEmail(auth, email.trim());
}

export async function loginKasirPin(userId, pin) {
  const auth = pastikanFirebaseAuth();
  const hasil = await apiRequest("/auth/pin", {
    method: "POST",
    body: { user_id: userId, pin },
    pakaiAuth: false,
  });
  const cred = await signInWithCustomToken(auth, hasil.custom_token);
  await cred.user.getIdToken(true);
  sesiSaatIni = await apiRequest("/auth/me");
  return sesiSaatIni;
}

export async function logoutUser() {
  if (firebaseAuth) {
    await signOut(firebaseAuth);
  }
  sesiSaatIni = null;
  window.location.href = "/login";
}

function inisialisasiAuthSaatMuat() {
  const btnLogout = document.getElementById("btn-logout");
  if (btnLogout) {
    btnLogout.addEventListener("click", () => {
      logoutUser().catch((err) => showToast(err.message, "error"));
    });
  }

  try {
    const auth = pastikanFirebaseAuth();
    onAuthStateChanged(auth, async (fbUser) => {
      const sesi = await muatSesiDariBackend(fbUser);
      if (sesiSiapResolve) {
        sesiSiapResolve(sesi);
        sesiSiapResolve = null;
      }
    });
  } catch (err) {
    console.warn("[auth.js] Firebase belum dikonfigurasi:", err.message);
    perbaruiHeaderDanNavigasi(null);
    if (sesiSiapResolve) {
      sesiSiapResolve(null);
      sesiSiapResolve = null;
    }
  }
}

inisialisasiAuthSaatMuat();
