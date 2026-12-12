// Utilitas format Rupiah, waktu WIB, toast notifikasi, dan modal konfirmasi.
// Diimpor oleh api.js, auth.js, login_page.js, dan users.js.

import { buatIkon } from "/static/js/icons.js";

export function formatRupiah(nominal) {
  const angka = Math.round(Number(nominal) || 0);
  const negatif = angka < 0 ? "-" : "";
  const absFormatted = Math.abs(angka).toLocaleString("id-ID");
  return `${negatif}Rp ${absFormatted}`;
}

export function tanggalWibHariIni() {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Jakarta",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(new Date());
  const map = Object.fromEntries(parts.map((p) => [p.type, p.value]));
  return `${map.year}-${map.month}-${map.day}`;
}

export function formatTanggalWib(tglStr) {
  if (!tglStr || typeof tglStr !== "string") return "-";
  const [tahun, bulan, hari] = tglStr.split("-");
  if (!tahun || !bulan || !hari) return tglStr;
  return `${hari}/${bulan}/${tahun}`;
}

export function showToast(pesan, tipe = "info") {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const styleMap = {
    success: { cls: "bg-[#15803D] text-white border-[#166534]", icon: "check-circle" },
    error: { cls: "bg-[#DC2626] text-white border-[#B91C1C]", icon: "alert-circle" },
    warning: { cls: "bg-[#D97706] text-white border-[#B45309]", icon: "alert-triangle" },
    info: { cls: "bg-[#1C1917] text-white border-[#292524]", icon: "info" },
  };
  const cfg = styleMap[tipe] || styleMap.info;

  const el = document.createElement("div");
  el.className = `pointer-events-auto animate-toast rounded-xl border px-3.5 py-2.5 text-xs font-semibold shadow-lg flex items-center gap-2.5 ${cfg.cls}`;
  const ic = buatIkon(cfg.icon, "w-4 h-4 opacity-95");
  const txt = document.createElement("span");
  txt.className = "leading-snug";
  txt.textContent = pesan;
  el.append(ic, txt);
  container.appendChild(el);

  window.setTimeout(() => {
    el.remove();
  }, 3600);
}

export function showConfirmModal(judul, pesan, labelOk = "Ya, Lanjutkan") {
  return new Promise((resolve) => {
    const backdrop = document.getElementById("app-modal-backdrop");
    const titleEl = document.getElementById("app-modal-title");
    const msgEl = document.getElementById("app-modal-message");
    const btnOk = document.getElementById("app-modal-confirm");
    const btnCancel = document.getElementById("app-modal-cancel");

    if (!backdrop || !titleEl || !msgEl || !btnOk || !btnCancel) {
      resolve(false);
      return;
    }

    titleEl.textContent = judul;
    msgEl.textContent = pesan;
    btnOk.textContent = labelOk;
    backdrop.classList.remove("hidden");

    const tutup = (hasil) => {
      backdrop.classList.add("hidden");
      btnOk.removeEventListener("click", onOk);
      btnCancel.removeEventListener("click", onCancel);
      resolve(hasil);
    };

    const onOk = () => tutup(true);
    const onCancel = () => tutup(false);

    btnOk.addEventListener("click", onOk);
    btnCancel.addEventListener("click", onCancel);
  });
}
