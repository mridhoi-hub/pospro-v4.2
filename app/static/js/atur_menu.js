// Pengendali CRUD Kategori, Menu, dan Emoji Picker di halaman Pengaturan (Atur).
// Diimpor oleh static/js/atur.js.

import { apiRequest } from "/static/js/api.js";
import { buatIkon } from "/static/js/icons.js";
import { formatRupiah, showConfirmModal, showToast } from "/static/js/utils.js";

const EMOJI_MENU = [
  "🍽️", "🍜", "🍲", "🍚", "🍛", "🍳",
  "🍗", "🍖", "🍤", "🥟", "🍡", "🥪",
  "🍟", "🌭", "🍕", "🍰", "🍩", "🍪",
  "☕", "🍵", "🧋", "🥤", "🧊", "🍊",
];

let onEmojiPilih = null;

export function pasangEmojiPicker() {
  const grid = document.getElementById("emoji-grid");
  const modal = document.getElementById("modal-emoji");
  grid.innerHTML = "";
  EMOJI_MENU.forEach((em) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "h-10 rounded-xl bg-[#F7F6F2] hover:bg-[#FDF1EC] border border-[#E5E1D8] text-xl flex items-center justify-center transition cursor-pointer";
    b.textContent = em;
    b.addEventListener("click", () => {
      if (onEmojiPilih) onEmojiPilih(em);
      modal.classList.add("hidden");
    });
    grid.appendChild(b);
  });
  document.getElementById("btn-tutup-emoji").addEventListener("click", () => modal.classList.add("hidden"));
}

export function bukaEmojiPicker(cb) {
  onEmojiPilih = cb;
  document.getElementById("modal-emoji").classList.remove("hidden");
}

export function renderKategoriKelola(bundle, onRefresh) {
  const wrap = document.getElementById("cat-manage-list");
  wrap.innerHTML = "";
  bundle.kategori.forEach((kat) => {
    const chip = document.createElement("span");
    chip.className = "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-[#F7F6F2] border border-[#E5E1D8] text-xs font-bold text-[#1C1917]";
    const lbl = document.createElement("span");
    lbl.textContent = kat;
    const del = document.createElement("button");
    del.type = "button";
    del.title = `Hapus kategori ${kat}`;
    del.className = "w-4 h-4 rounded-full hover:bg-[#FEF2F2] text-[#DC2626] flex items-center justify-center transition cursor-pointer";
    del.appendChild(buatIkon("x", "w-3 h-3"));
    del.addEventListener("click", async () => {
      try {
        await apiRequest(`/api/kategori/${encodeURIComponent(kat)}`, { method: "DELETE" });
        showToast(`Kategori "${kat}" dihapus`, "success");
        await onRefresh();
      } catch (err) { showToast(err.message, "error"); }
    });
    chip.append(lbl, del);
    wrap.appendChild(chip);
  });

  ["add-menu-kat", "edit-menu-kat"].forEach((id) => {
    const sel = document.getElementById(id);
    if (!sel) return;
    const lama = sel.value;
    sel.innerHTML = "";
    bundle.kategori.forEach((k) => {
      const o = document.createElement("option");
      o.value = k;
      o.textContent = k;
      if (k === lama) o.selected = true;
      sel.appendChild(o);
    });
  });
}

export function renderMenuKelola(bundle, onEdit, onRefresh) {
  const wrap = document.getElementById("menu-manage-list");
  wrap.innerHTML = "";
  if (!bundle.menu.length) {
    const p = document.createElement("p");
    p.className = "text-xs text-[#9C9488] font-semibold";
    p.textContent = "Belum ada menu terdaftar.";
    wrap.appendChild(p);
    return;
  }

  bundle.menu.forEach((m) => {
    const row = document.createElement("div");
    row.className = "rounded-xl border border-[#E5E1D8] bg-[#F7F6F2]/70 px-3 py-2.5 flex items-center justify-between gap-2.5";
    const left = document.createElement("div");
    left.className = "flex items-center gap-2.5 min-w-0 flex-1";
    const iko = document.createElement("div");
    iko.className = "w-9 h-9 rounded-xl bg-white border border-[#E5E1D8] flex items-center justify-center text-lg shrink-0";
    iko.textContent = m.ikon || "🍽️";
    const info = document.createElement("div");
    info.className = "min-w-0";
    const nm = document.createElement("p");
    nm.className = `text-xs font-extrabold truncate ${m.aktif ? "text-[#1C1917]" : "text-[#9C9488] line-through"}`;
    nm.textContent = m.nama;
    const sub = document.createElement("p");
    sub.className = "text-[11px] font-semibold text-[#6B6459]";
    sub.textContent = `${m.kat} · ${formatRupiah(m.harga)}`;
    info.append(nm, sub);
    left.append(iko, info);

    const aksi = document.createElement("div");
    aksi.className = "flex items-center gap-1.5 shrink-0";
    const btnAktif = document.createElement("button");
    btnAktif.type = "button";
    btnAktif.className = `px-2.5 py-1 rounded-lg text-[10px] font-extrabold border transition cursor-pointer ${
      m.aktif
        ? "bg-[#ECFDF5] border-[#BBF7D0] text-[#15803D]"
        : "bg-[#F0EEE8] border-[#E5E1D8] text-[#6B6459]"
    }`;
    btnAktif.textContent = m.aktif ? "Aktif" : "Off";
    btnAktif.addEventListener("click", async () => {
      await apiRequest(`/api/menu/${encodeURIComponent(m.id)}`, { method: "PATCH", body: { aktif: !m.aktif } });
      await onRefresh();
    });
    const btnEdit = document.createElement("button");
    btnEdit.type = "button";
    btnEdit.title = "Edit menu";
    btnEdit.className = "w-7 h-7 rounded-lg border border-[#E5E1D8] bg-white hover:bg-[#F0EEE8] text-[#6B6459] flex items-center justify-center transition cursor-pointer";
    btnEdit.appendChild(buatIkon("edit", "w-3.5 h-3.5"));
    btnEdit.addEventListener("click", () => onEdit(m));
    const btnDel = document.createElement("button");
    btnDel.type = "button";
    btnDel.title = "Hapus menu";
    btnDel.className = "w-7 h-7 rounded-lg border border-[#FECACA] bg-[#FEF2F2] hover:bg-[#FEE2E2] text-[#DC2626] flex items-center justify-center transition cursor-pointer";
    btnDel.appendChild(buatIkon("trash", "w-3.5 h-3.5"));
    btnDel.addEventListener("click", async () => {
      const ok = await showConfirmModal("Hapus Menu", `Hapus menu "${m.nama}"?`, "Ya, Hapus");
      if (!ok) return;
      await apiRequest(`/api/menu/${encodeURIComponent(m.id)}`, { method: "DELETE" });
      showToast("Menu dihapus", "success");
      await onRefresh();
    });
    aksi.append(btnAktif, btnEdit, btnDel);
    row.append(left, aksi);
    wrap.appendChild(row);
  });
}
