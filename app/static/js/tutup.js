// Pengendali halaman Tutup Kasir: preview selisih kas & QRIS dari server, simpan unik per tgl, dan riwayat.
// Dimuat oleh templates/tutup.html.

import { apiRequest } from "/static/js/api.js";
import { tungguSesiSiap } from "/static/js/auth.js";
import { buatIkon } from "/static/js/icons.js";
import { formatRupiah, formatTanggalWib, showConfirmModal, showToast, tanggalWibHariIni } from "/static/js/utils.js";

const state = {
  isAdmin: false,
  riwayat: [],
};

const el = {
  tgl: document.getElementById("rekap-tgl"),
  ket: document.getElementById("rekap-ket"),
  fisik: document.getElementById("rekap-fisik"),
  livin: document.getElementById("rekap-livin"),
  list: document.getElementById("rekap-list"),
  modalEdit: document.getElementById("modal-edit-rekap"),
  formEdit: document.getElementById("form-edit-rekap"),
};

function formatSelisih(elTarget, nilai) {
  if (nilai === 0) {
    elTarget.textContent = "Klop ✓";
    elTarget.className = "font-extrabold font-mono text-[#15803D]";
  } else if (nilai > 0) {
    elTarget.textContent = `+${formatRupiah(nilai)}`;
    elTarget.className = "font-extrabold font-mono text-[#B45309]";
  } else {
    elTarget.textContent = `−${formatRupiah(-nilai)}`;
    elTarget.className = "font-extrabold font-mono text-[#DC2626]";
  }
}

async function muatPreview() {
  const tgl = el.tgl.value || tanggalWibHariIni();
  const fisik = parseInt(el.fisik.value, 10) || 0;
  const livin = parseInt(el.livin.value, 10) || 0;
  try {
    const p = await apiRequest(`/api/rekap/preview?tgl=${encodeURIComponent(tgl)}&uang_fisik_laci=${fisik}&total_qris_livin=${livin}`);
    document.getElementById("rp-tunai-app").textContent = formatRupiah(p.tunai_tercatat_app);
    document.getElementById("rp-piutang-tunai").textContent = formatRupiah(p.cicilan_piutang_tunai);
    document.getElementById("rp-hutang-laci").textContent = formatRupiah(p.cicilan_hutang_tunai_laci);
    document.getElementById("rp-kas-diharapkan").textContent = formatRupiah(p.kas_tunai_diharapkan);
    document.getElementById("rp-fisik").textContent = formatRupiah(p.uang_fisik_laci);
    formatSelisih(document.getElementById("rp-selisih-kas"), p.selisih_kas);

    document.getElementById("rp-qris-count").textContent = String(p.qris_transaksi_count);
    document.getElementById("rp-qris-app").textContent = formatRupiah(p.qris_tercatat_app);
    document.getElementById("rp-qris-livin").textContent = formatRupiah(p.total_qris_livin);
    formatSelisih(document.getElementById("rp-selisih-qris"), p.selisih_qris);
    document.getElementById("rp-omset-kotor").textContent = formatRupiah(p.omset_kotor);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderRiwayat() {
  el.list.innerHTML = "";
  if (!state.riwayat.length) {
    const empty = document.createElement("div");
    empty.className = "pos-card p-6 text-center text-xs font-bold text-[#9C9488]";
    empty.textContent = "Belum ada riwayat rekap.";
    el.list.appendChild(empty);
    return;
  }

  state.riwayat.forEach((r) => {
    const card = document.createElement("div");
    card.className = "pos-card px-3.5 py-3 flex items-center justify-between gap-3";

    const info = document.createElement("div");
    info.className = "min-w-0 flex-1";
    const nm = document.createElement("p");
    nm.className = "text-xs font-extrabold text-[#1C1917] truncate";
    nm.textContent = r.ket;
    const sub = document.createElement("p");
    sub.className = "text-[11px] text-[#9C9488] font-semibold mt-0.5";
    sub.textContent = `${formatTanggalWib(r.tgl)} · Tunai ${formatRupiah(r.uang_fisik_laci)} · QRIS ${formatRupiah(r.total_qris_livin)}`;
    info.append(nm, sub);

    const omset = document.createElement("span");
    omset.className = "text-xs font-extrabold font-mono text-[#15803D] shrink-0";
    omset.textContent = formatRupiah(r.omset_kotor);

    card.append(info, omset);
    if (state.isAdmin) {
      const aksi = document.createElement("div");
      aksi.className = "flex gap-1.5 shrink-0";
      const btnEdit = document.createElement("button");
      btnEdit.type = "button";
      btnEdit.title = "Edit rekap";
      btnEdit.className = "w-7 h-7 rounded-lg border border-[#E5E1D8] bg-[#F7F6F2] hover:bg-[#F0EEE8] text-[#6B6459] flex items-center justify-center transition cursor-pointer";
      btnEdit.appendChild(buatIkon("edit", "w-3.5 h-3.5"));
      btnEdit.addEventListener("click", () => {
        document.getElementById("edit-rekap-id").value = r.id;
        document.getElementById("edit-rekap-ket").value = r.ket;
        document.getElementById("edit-rekap-fisik").value = r.uang_fisik_laci;
        document.getElementById("edit-rekap-livin").value = r.total_qris_livin;
        el.modalEdit.classList.remove("hidden");
      });

      const btnDel = document.createElement("button");
      btnDel.type = "button";
      btnDel.title = "Hapus rekap";
      btnDel.className = "w-7 h-7 rounded-lg border border-[#FECACA] bg-[#FEF2F2] hover:bg-[#FEE2E2] text-[#DC2626] flex items-center justify-center transition cursor-pointer";
      btnDel.appendChild(buatIkon("trash", "w-3.5 h-3.5"));
      btnDel.addEventListener("click", async () => {
        const ok = await showConfirmModal("Hapus Rekap", `Hapus rekap tanggal ${formatTanggalWib(r.tgl)}?`, "Ya, Hapus");
        if (!ok) return;
        try {
          await apiRequest(`/api/rekap/${encodeURIComponent(r.id)}`, { method: "DELETE" });
          showToast("Rekap dihapus", "success");
          await muatRiwayat();
        } catch (err) {
          showToast(err.message, "error");
        }
      });

      aksi.append(btnEdit, btnDel);
      card.appendChild(aksi);
    }
    el.list.appendChild(card);
  });
}

async function muatRiwayat() {
  try {
    state.riwayat = await apiRequest("/api/rekap");
    renderRiwayat();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.getElementById("btn-preview-rekap").addEventListener("click", muatPreview);
el.tgl.addEventListener("change", muatPreview);
el.fisik.addEventListener("input", muatPreview);
el.livin.addEventListener("input", muatPreview);

document.getElementById("btn-simpan-rekap").addEventListener("click", async () => {
  try {
    const saved = await apiRequest("/api/rekap", {
      method: "POST",
      body: {
        tgl: el.tgl.value,
        ket: el.ket.value.trim() || "Tutup kasir",
        uang_fisik_laci: parseInt(el.fisik.value, 10) || 0,
        total_qris_livin: parseInt(el.livin.value, 10) || 0,
      },
    });
    showToast(saved.diperbarui ? `Rekap ${saved.tgl} diperbarui` : `Rekap ${saved.tgl} tersimpan`, "success");
    await muatRiwayat();
    await muatPreview();
  } catch (err) {
    showToast(err.message, "error");
  }
});

document.getElementById("btn-batal-edit-rekap").addEventListener("click", () => el.modalEdit.classList.add("hidden"));
el.formEdit.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("edit-rekap-id").value;
  try {
    await apiRequest(`/api/rekap/${encodeURIComponent(id)}`, {
      method: "PATCH",
      body: {
        ket: document.getElementById("edit-rekap-ket").value.trim(),
        uang_fisik_laci: parseInt(document.getElementById("edit-rekap-fisik").value, 10) || 0,
        total_qris_livin: parseInt(document.getElementById("edit-rekap-livin").value, 10) || 0,
      },
    });
    el.modalEdit.classList.add("hidden");
    showToast("Rekap diperbarui", "success");
    await muatRiwayat();
  } catch (err) {
    showToast(err.message, "error");
  }
});

async function mulai() {
  const sesi = await tungguSesiSiap();
  if (!sesi) {
    window.location.href = "/login";
    return;
  }
  state.isAdmin = sesi.role === "admin";
  el.tgl.value = tanggalWibHariIni();
  await Promise.all([muatPreview(), muatRiwayat()]);
}

mulai();
