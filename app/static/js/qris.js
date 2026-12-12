// Pengendali modal QRIS dinamis: meminta string QRIS dari server dan merender QRious.
// Diimpor oleh cart.js dan calculator.js.

import { apiRequest } from "/static/js/api.js";
import { formatRupiah, showToast } from "/static/js/utils.js";

let activeConfirmFn = null;

function renderCanvasQr(qrisString) {
  const canvas = document.getElementById("qris-canvas");
  if (!canvas) return;

  if (window.QRious) {
    new window.QRious({
      element: canvas,
      value: qrisString,
      size: 245,
      level: "M",
      background: "#FFFFFF",
      foreground: "#18160F",
      padding: 6,
    });
    // Pastikan posisi kanvas terkunci rapi di tengah
    canvas.style.display = "block";
    canvas.style.margin = "0 auto";
    return;
  }

  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#FFFFFF";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#18160F";
  ctx.font = "12px sans-serif";
  ctx.textAlign = "center";
  ctx.fillText("QRious belum termuat", canvas.width / 2, canvas.height / 2);
}

export async function tampilkanModalQris({ nominal, onConfirm }) {
  const modal = document.getElementById("modal-qris");
  const totalLabel = document.getElementById("qris-total-label");
  const errBox = document.getElementById("qris-error-box");
  const btnKonf = document.getElementById("btn-qris-konfirmasi");

  if (!modal || !totalLabel || !errBox || !btnKonf) return;

  totalLabel.textContent = formatRupiah(nominal);
  errBox.classList.add("hidden");
  errBox.textContent = "";
  activeConfirmFn = onConfirm;
  btnKonf.disabled = true;
  modal.classList.remove("hidden");

  try {
    const res = await apiRequest("/api/qris/generate", {
      method: "POST",
      body: { nominal: Math.round(Number(nominal) || 0) },
    });
    renderCanvasQr(res.qris_string);
    btnKonf.disabled = false;
  } catch (err) {
    errBox.textContent = err.message;
    errBox.classList.remove("hidden");
    showToast(err.message, "error");
  }
}

export function pasangEventQrisModal() {
  const modal = document.getElementById("modal-qris");
  if (!modal) return;

  document.getElementById("btn-qris-batal")?.addEventListener("click", () => {
    modal.classList.add("hidden");
    activeConfirmFn = null;
  });

  document.getElementById("btn-qris-konfirmasi")?.addEventListener("click", async () => {
    if (typeof activeConfirmFn !== "function") return;
    const fn = activeConfirmFn;
    modal.classList.add("hidden");
    activeConfirmFn = null;
    await fn();
  });
}
