// Pengendali halaman manajemen kasir (users.html), khusus Admin.
// Aman saat koleksi kp_users kosong dan memakai modal konfirmasi kustom.

import { apiRequest } from "/static/js/api.js";
import { tungguSesiSiap } from "/static/js/auth.js";
import { buatIkon } from "/static/js/icons.js";
import { formatTanggalWib, showConfirmModal, showToast } from "/static/js/utils.js";

const el = {
  guardBanner: document.getElementById("users-guard-banner"),
  pageContent: document.getElementById("users-page-content"),
  formTambah: document.getElementById("form-tambah-kasir"),
  inputNama: document.getElementById("input-nama-kasir"),
  inputPin: document.getElementById("input-pin-kasir"),
  countBadge: document.getElementById("users-count-badge"),
  emptyState: document.getElementById("users-empty-state"),
  listContainer: document.getElementById("users-list"),
};

function buatTombolAksi(teks, iconName, classExtra, onClick) {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = `inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold border transition cursor-pointer ${classExtra}`;
  if (iconName) btn.appendChild(buatIkon(iconName, "w-3.5 h-3.5"));
  const span = document.createElement("span");
  span.textContent = teks;
  btn.appendChild(span);
  btn.addEventListener("click", onClick);
  return btn;
}

function renderDaftarKasir(users) {
  const daftar = Array.isArray(users) ? users : [];
  el.countBadge.textContent = `${daftar.length} kasir`;
  el.listContainer.innerHTML = "";
  el.emptyState.classList.toggle("hidden", daftar.length > 0);

  const sekarangTs = Math.floor(Date.now() / 1000);
  daftar.forEach((user) => {
    const terkunci = Boolean(user.terkunci_sampai_ts && user.terkunci_sampai_ts > sekarangTs);
    const kartu = document.createElement("div");
    kartu.className = "rounded-2xl border border-[#E5E1D8] bg-[#F7F6F2]/60 p-3.5 sm:p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3";

    const leftWrap = document.createElement("div");
    leftWrap.className = "flex items-center gap-3 min-w-0";

    const avatar = document.createElement("div");
    avatar.className = user.aktif
      ? "w-10 h-10 rounded-full bg-[#FDF1EC] border border-[#F5CFC1] text-[#C84B24] font-extrabold text-sm flex items-center justify-center shrink-0 uppercase"
      : "w-10 h-10 rounded-full bg-[#F0EEE8] border border-[#E5E1D8] text-[#9C9488] font-extrabold text-sm flex items-center justify-center shrink-0 uppercase";
    avatar.textContent = (user.nama || "K").slice(0, 2);

    const info = document.createElement("div");
    info.className = "min-w-0";
    const barisJudul = document.createElement("div");
    barisJudul.className = "flex items-center gap-2 flex-wrap";

    const namaEl = document.createElement("p");
    namaEl.className = "text-sm font-extrabold text-[#1C1917] truncate";
    namaEl.textContent = user.nama;
    barisJudul.appendChild(namaEl);

    const statusEl = document.createElement("span");
    statusEl.className = user.aktif
      ? "px-2 py-0.5 rounded-full bg-[#ECFDF5] border border-[#BBF7D0] text-[#15803D] text-[10px] font-extrabold"
      : "px-2 py-0.5 rounded-full bg-[#F0EEE8] border border-[#E5E1D8] text-[#6B6459] text-[10px] font-extrabold";
    statusEl.textContent = user.aktif ? "Aktif" : "Nonaktif";
    barisJudul.appendChild(statusEl);

    if (terkunci) {
      const lockEl = document.createElement("span");
      lockEl.className = "px-2 py-0.5 rounded-full bg-[#FEF2F2] border border-[#FECACA] text-[#DC2626] text-[10px] font-extrabold";
      lockEl.textContent = "Terkunci 5x salah";
      barisJudul.appendChild(lockEl);
    }

    const metaEl = document.createElement("p");
    metaEl.className = "text-[11px] font-medium text-[#6B6459] mt-0.5";
    metaEl.textContent = `Dibuat: ${formatTanggalWib(user.dibuat_tgl)} · Gagal PIN: ${user.gagal_pin || 0}`;

    info.append(barisJudul, metaEl);
    leftWrap.append(avatar, info);

    const aksiWrap = document.createElement("div");
    aksiWrap.className = "flex items-center gap-2 flex-wrap";

    if (terkunci || (user.gagal_pin || 0) > 0) {
      aksiWrap.appendChild(
        buatTombolAksi("Buka Kunci", "lock-open", "border-[#FDE68A] bg-[#FFFBEB] text-[#B45309] hover:bg-[#FEF3C7]", () =>
          ubahKasir(user.id, { reset_kunci: true }, "Kunci PIN kasir dibuka")
        )
      );
    }

    aksiWrap.appendChild(
      buatTombolAksi(
        user.aktif ? "Nonaktifkan" : "Aktifkan",
        "power",
        "border-[#E5E1D8] bg-white text-[#1C1917] hover:bg-[#F0EEE8]",
        () => ubahKasir(user.id, { aktif: !user.aktif }, "Status kasir diperbarui")
      )
    );

    aksiWrap.appendChild(
      buatTombolAksi("Hapus", "trash", "border-[#FECACA] bg-[#FEF2F2] text-[#DC2626] hover:bg-[#FEE2E2]", () =>
        hapusKasir(user)
      )
    );

    kartu.append(leftWrap, aksiWrap);
    el.listContainer.appendChild(kartu);
  });
}

async function muatUsers() {
  try {
    const users = await apiRequest("/api/users");
    renderDaftarKasir(users);
  } catch (err) {
    showToast(err.message, "error");
    renderDaftarKasir([]);
  }
}

async function ubahKasir(userId, payload, pesanSukses) {
  try {
    await apiRequest(`/api/users/${encodeURIComponent(userId)}`, {
      method: "PATCH",
      body: payload,
    });
    showToast(pesanSukses, "success");
    await muatUsers();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function hapusKasir(user) {
  const ya = await showConfirmModal(
    "Hapus Kasir",
    `Yakin ingin menghapus akun kasir "${user.nama}"?`,
    "Ya, Hapus"
  );
  if (!ya) return;
  try {
    await apiRequest(`/api/users/${encodeURIComponent(user.id)}`, { method: "DELETE" });
    showToast("Kasir berhasil dihapus", "success");
    await muatUsers();
  } catch (err) {
    showToast(err.message, "error");
  }
}

el.formTambah.addEventListener("submit", async (event) => {
  event.preventDefault();
  const nama = el.inputNama.value.trim();
  const pin = el.inputPin.value.trim();

  if (!/^\d{4}$/.test(pin)) {
    showToast("PIN wajib tepat 4 digit angka", "warning");
    return;
  }

  try {
    await apiRequest("/api/users", {
      method: "POST",
      body: { nama, pin, aktif: true },
    });
    el.formTambah.reset();
    showToast(`Kasir ${nama} berhasil ditambahkan`, "success");
    await muatUsers();
  } catch (err) {
    showToast(err.message, "error");
  }
});

async function mulai() {
  el.guardBanner.classList.remove("hidden");
  const sesi = await tungguSesiSiap();

  if (!sesi) {
    window.location.href = "/login";
    return;
  }

  if (sesi.role !== "admin") {
    el.guardBanner.textContent = "Halaman Users hanya dapat diakses oleh Admin.";
    return;
  }

  el.guardBanner.classList.add("hidden");
  el.pageContent.classList.remove("hidden");
  await muatUsers();
}

mulai();
