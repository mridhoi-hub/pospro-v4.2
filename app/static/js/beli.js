// Pengendali halaman Pengeluaran (Beli): input multi-baris, opsi hutang, riwayat per tanggal, & edit/hapus admin.
// Dimuat oleh templates/beli.html.

import { apiRequest } from "/static/js/api.js";
import { tungguSesiSiap } from "/static/js/auth.js";
import { buatIkon } from "/static/js/icons.js";
import { formatRupiah, formatTanggalWib, showConfirmModal, showToast, tanggalWibHariIni } from "/static/js/utils.js";

const KATEGORI_BELI = ["Bahan Baku", "Operasional", "Peralatan", "Lainnya"];

const state = {
  isAdmin: false,
  rows: [],
  riwayat: [],
};

const el = {
  tgl: document.getElementById("beli-tgl"),
  rowsWrap: document.getElementById("beli-rows"),
  totalPreview: document.getElementById("beli-total-preview"),
  listWrap: document.getElementById("beli-list"),
  modalEdit: document.getElementById("modal-edit-beli"),
  formEdit: document.getElementById("form-edit-beli"),
};

function buatBarisKosong() {
  return { ket: "", kat: "Bahan Baku", nominal: "", is_hutang: false, nama_pihak: "", jatuh_tempo: "" };
}

function updateTotalPreview() {
  const tot = state.rows.reduce((s, r) => s + (parseInt(r.nominal, 10) || 0), 0);
  el.totalPreview.textContent = formatRupiah(tot);
}

function renderBarisForm() {
  el.rowsWrap.innerHTML = "";
  state.rows.forEach((row, idx) => {
    const box = document.createElement("div");
    box.className = "rounded-xl border border-[#E5E1D8] bg-[#F7F6F2] p-3 space-y-2 relative";

    if (state.rows.length > 1) {
      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.title = "Hapus baris";
      delBtn.className = "absolute top-2.5 right-2.5 w-6 h-6 rounded-lg border border-[#E5E1D8] bg-white hover:bg-[#FEF2F2] text-[#DC2626] flex items-center justify-center transition cursor-pointer";
      delBtn.appendChild(buatIkon("x", "w-3.5 h-3.5"));
      delBtn.addEventListener("click", () => {
        state.rows.splice(idx, 1);
        renderBarisForm();
      });
      box.appendChild(delBtn);
    }

    const inpKet = document.createElement("input");
    inpKet.type = "text";
    inpKet.maxLength = 100;
    inpKet.value = row.ket;
    inpKet.placeholder = "Keterangan bahan / item...";
    inpKet.className = "w-full rounded-xl border border-[#E5E1D8] bg-white px-3 py-2 text-xs font-semibold text-[#1C1917] pr-9";
    inpKet.addEventListener("input", (e) => {
      state.rows[idx].ket = e.target.value;
    });

    const grid2 = document.createElement("div");
    grid2.className = "grid grid-cols-2 gap-2";

    const selKat = document.createElement("select");
    selKat.className = "rounded-xl border border-[#E5E1D8] bg-white px-2.5 py-2 text-xs font-semibold text-[#1C1917]";
    KATEGORI_BELI.forEach((k) => {
      const opt = document.createElement("option");
      opt.value = k;
      opt.textContent = k;
      opt.selected = row.kat === k;
      selKat.appendChild(opt);
    });
    selKat.addEventListener("change", (e) => {
      state.rows[idx].kat = e.target.value;
    });

    const inpNom = document.createElement("input");
    inpNom.type = "number";
    inpNom.min = "1";
    inpNom.value = row.nominal;
    inpNom.placeholder = "Nominal (Rp)";
    inpNom.className = "rounded-xl border border-[#E5E1D8] bg-white px-2.5 py-2 text-xs font-bold font-mono text-[#1C1917]";
    inpNom.addEventListener("input", (e) => {
      state.rows[idx].nominal = e.target.value;
      updateTotalPreview();
    });

    grid2.append(selKat, inpNom);

    const hutangToggleWrap = document.createElement("label");
    hutangToggleWrap.className = "flex items-center gap-2 text-xs font-bold text-[#6B6459] cursor-pointer pt-1";
    const chkHutang = document.createElement("input");
    chkHutang.type = "checkbox";
    chkHutang.checked = row.is_hutang;
    chkHutang.className = "w-4 h-4 accent-[#C84B24] rounded";
    const lblHutang = document.createElement("span");
    lblHutang.textContent = "Belanja ini hutang ke supplier";
    hutangToggleWrap.append(chkHutang, lblHutang);

    const hutangDetail = document.createElement("div");
    hutangDetail.className = row.is_hutang ? "grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1" : "hidden";

    const inpPihak = document.createElement("input");
    inpPihak.type = "text";
    inpPihak.maxLength = 80;
    inpPihak.value = row.nama_pihak;
    inpPihak.placeholder = "Nama supplier (wajib jika hutang)";
    inpPihak.className = "rounded-xl border border-[#FDE68A] bg-white px-2.5 py-1.5 text-xs font-semibold text-[#1C1917]";
    inpPihak.addEventListener("input", (e) => {
      state.rows[idx].nama_pihak = e.target.value;
    });

    const inpTempo = document.createElement("input");
    inpTempo.type = "date";
    inpTempo.value = row.jatuh_tempo;
    inpTempo.className = "rounded-xl border border-[#FDE68A] bg-white px-2.5 py-1.5 text-xs font-semibold text-[#1C1917]";
    inpTempo.addEventListener("change", (e) => {
      state.rows[idx].jatuh_tempo = e.target.value;
    });

    hutangDetail.append(inpPihak, inpTempo);
    chkHutang.addEventListener("change", (e) => {
      state.rows[idx].is_hutang = e.target.checked;
      hutangDetail.className = e.target.checked ? "grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1" : "hidden";
    });

    box.append(inpKet, grid2, hutangToggleWrap, hutangDetail);
    el.rowsWrap.appendChild(box);
  });
  updateTotalPreview();
}

function renderRiwayat() {
  el.listWrap.innerHTML = "";
  if (!state.riwayat.length) {
    const empty = document.createElement("div");
    empty.className = "pos-card p-6 text-center text-xs font-bold text-[#9C9488]";
    empty.textContent = "Belum ada catatan pengeluaran.";
    el.listWrap.appendChild(empty);
    return;
  }

  const groups = new Map();
  state.riwayat.forEach((b) => {
    const key = b.tgl || "";
    if (!groups.has(key)) {
      groups.set(key, {
        items: [],
        totalItems: 0,
        backendTotal: typeof b.total_harian === "number" ? b.total_harian : null,
        backendCount: typeof b.jumlah_harian === "number" ? b.jumlah_harian : null,
      });
    }
    const group = groups.get(key);
    group.items.push(b);
    group.totalItems += Number(b.nominal) || 0;
    if (group.backendTotal == null && typeof b.total_harian === "number") {
      group.backendTotal = b.total_harian;
    }
    if (group.backendCount == null && typeof b.jumlah_harian === "number") {
      group.backendCount = b.jumlah_harian;
    }
  });

  groups.forEach((group, tgl) => {
    const section = document.createElement("section");
    section.className = "space-y-2";

    const totalHarian = group.backendTotal != null ? group.backendTotal : group.totalItems;
    const jumlahHarian = group.backendCount != null ? group.backendCount : group.items.length;

    const heading = document.createElement("div");
    heading.className = "rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3.5 py-2.5 flex items-center justify-between gap-3";

    const dateInfo = document.createElement("div");
    dateInfo.className = "min-w-0";
    const date = document.createElement("p");
    date.className = "text-xs font-extrabold text-[#1C1917]";
    date.textContent = tgl ? formatTanggalWib(tgl) : "Tanggal tidak diketahui";
    const count = document.createElement("p");
    count.className = "text-[10px] font-semibold text-[#9C9488] mt-0.5";
    count.textContent = `${jumlahHarian} catatan`;
    dateInfo.append(date, count);

    const totalBox = document.createElement("div");
    totalBox.className = "text-right shrink-0";
    const totalLabel = document.createElement("span");
    totalLabel.className = "block text-[10px] font-bold text-[#9C9488]";
    totalLabel.textContent = "Total Tanggal Ini";
    const dayTotal = document.createElement("span");
    dayTotal.className = "text-sm font-extrabold font-mono text-[#DC2626]";
    dayTotal.textContent = formatRupiah(totalHarian);
    totalBox.append(totalLabel, dayTotal);

    heading.append(dateInfo, totalBox);
    section.appendChild(heading);

    group.items.forEach((b) => {
      const card = document.createElement("div");
      card.className = "pos-card px-3.5 py-3 flex items-center justify-between gap-3";

      const info = document.createElement("div");
      info.className = "min-w-0 flex-1";
      const rowTitle = document.createElement("div");
      rowTitle.className = "flex items-center gap-1.5 flex-wrap";
      const nm = document.createElement("p");
      nm.className = "text-xs font-extrabold text-[#1C1917]";
      nm.textContent = b.ket;
      rowTitle.appendChild(nm);

      if (b.is_hutang) {
        const badge = document.createElement("span");
        badge.className = "px-1.5 py-0.5 rounded-md bg-[#FFFBEB] border border-[#FDE68A] text-[#B45309] text-[10px] font-extrabold";
        badge.textContent = "HUTANG";
        rowTitle.appendChild(badge);
      }

      const sub = document.createElement("p");
      sub.className = "text-[11px] text-[#9C9488] font-semibold mt-0.5";
      sub.textContent = b.nama_pihak ? `${b.kat} · ${b.nama_pihak}` : b.kat;
      info.append(rowTitle, sub);

      const nom = document.createElement("span");
      nom.className = "text-xs font-extrabold font-mono text-[#DC2626] shrink-0";
      nom.textContent = formatRupiah(b.nominal);

      card.append(info, nom);
      if (state.isAdmin) {
        const aksi = document.createElement("div");
        aksi.className = "flex gap-1.5 shrink-0";
        const btnEdit = document.createElement("button");
        btnEdit.type = "button";
        btnEdit.title = "Edit pengeluaran";
        btnEdit.className = "w-7 h-7 rounded-lg border border-[#E5E1D8] bg-[#F7F6F2] hover:bg-[#F0EEE8] text-[#6B6459] flex items-center justify-center transition cursor-pointer";
        btnEdit.appendChild(buatIkon("edit", "w-3.5 h-3.5"));
        btnEdit.addEventListener("click", () => bukaEditBeli(b));

        const btnDel = document.createElement("button");
        btnDel.type = "button";
        btnDel.title = "Hapus pengeluaran";
        btnDel.className = "w-7 h-7 rounded-lg border border-[#FECACA] bg-[#FEF2F2] hover:bg-[#FEE2E2] text-[#DC2626] flex items-center justify-center transition cursor-pointer";
        btnDel.appendChild(buatIkon("trash", "w-3.5 h-3.5"));
        btnDel.addEventListener("click", () => hapusBeli(b));

        aksi.append(btnEdit, btnDel);
        card.appendChild(aksi);
      }
      section.appendChild(card);
    });
    el.listWrap.appendChild(section);
  });
}

function bukaEditBeli(b) {
  document.getElementById("edit-beli-id").value = b.id;
  document.getElementById("edit-beli-tgl").value = b.tgl;
  document.getElementById("edit-beli-ket").value = b.ket;
  document.getElementById("edit-beli-kat").value = b.kat;
  document.getElementById("edit-beli-nom").value = b.nominal;
  el.modalEdit.classList.remove("hidden");
}

async function hapusBeli(b) {
  const ok = await showConfirmModal("Hapus Pengeluaran", `Hapus pengeluaran "${b.ket}"?`, "Ya, Hapus");
  if (!ok) return;
  try {
    await apiRequest(`/api/beli/${encodeURIComponent(b.id)}`, { method: "DELETE" });
    showToast("Pengeluaran dihapus", "success");
    await muatRiwayat();
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function muatRiwayat() {
  try {
    state.riwayat = await apiRequest("/api/beli");
    renderRiwayat();
  } catch (err) {
    showToast(err.message, "error");
  }
}

document.getElementById("btn-tambah-baris").addEventListener("click", () => {
  state.rows.push(buatBarisKosong());
  renderBarisForm();
});

document.getElementById("btn-simpan-beli").addEventListener("click", async () => {
  const valid = state.rows
    .filter((r) => r.ket.trim() && (parseInt(r.nominal, 10) || 0) > 0)
    .map((r) => ({
      ket: r.ket.trim(),
      kat: r.kat,
      nominal: parseInt(r.nominal, 10),
      is_hutang: r.is_hutang,
      nama_pihak: r.is_hutang ? r.nama_pihak.trim() : null,
      jatuh_tempo: r.is_hutang && r.jatuh_tempo ? r.jatuh_tempo : null,
    }));

  if (!valid.length) {
    showToast("Isi minimal 1 item dengan keterangan dan nominal", "warning");
    return;
  }

  try {
    await apiRequest("/api/beli", {
      method: "POST",
      body: { tgl: el.tgl.value, items: valid },
    });
    state.rows = [buatBarisKosong()];
    renderBarisForm();
    showToast(`${valid.length} pengeluaran tersimpan`, "success");
    await muatRiwayat();
  } catch (err) {
    showToast(err.message, "error");
  }
});

document.getElementById("btn-batal-edit-beli").addEventListener("click", () => el.modalEdit.classList.add("hidden"));
el.formEdit.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("edit-beli-id").value;
  try {
    await apiRequest(`/api/beli/${encodeURIComponent(id)}`, {
      method: "PATCH",
      body: {
        tgl: document.getElementById("edit-beli-tgl").value,
        ket: document.getElementById("edit-beli-ket").value.trim(),
        kat: document.getElementById("edit-beli-kat").value,
        nominal: parseInt(document.getElementById("edit-beli-nom").value, 10),
      },
    });
    el.modalEdit.classList.add("hidden");
    showToast("Pengeluaran diperbarui", "success");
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
  state.rows = [buatBarisKosong()];
  renderBarisForm();
  await muatRiwayat();
}

mulai();
