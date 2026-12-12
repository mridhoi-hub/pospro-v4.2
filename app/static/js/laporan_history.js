// Renderer daftar riwayat Penjualan POS, Rekap Tutup Kasir, & Pengeluaran di halaman Laporan.
// Diimpor oleh static/js/report.js.

import { buatIkon } from "/static/js/icons.js";
import { formatRupiah, formatTanggalWib } from "/static/js/utils.js";

function buatPesanKosong(teks) {
  const d = document.createElement("div");
  d.className = "pos-card p-5 text-center text-xs font-bold text-[#9C9488]";
  d.textContent = teks;
  return d;
}

function buatTombolIkon(iconName, title, cls, handler) {
  const b = document.createElement("button");
  b.type = "button";
  b.title = title;
  b.className = `w-7 h-7 rounded-lg border flex items-center justify-center transition cursor-pointer ${cls}`;
  b.appendChild(buatIkon(iconName, "w-3.5 h-3.5"));
  b.addEventListener("click", handler);
  return b;
}

export function renderHistoryJual(juals, isAdmin, aksi) {
  const wrap = document.getElementById("lap-jual-list");
  wrap.innerHTML = "";
  if (!juals.length) { wrap.appendChild(buatPesanKosong("Tidak ada penjualan pada periode ini.")); return; }

  juals.forEach((j) => {
    const card = document.createElement("div");
    card.className = "pos-card px-3.5 py-2.5 flex items-center justify-between gap-2.5";

    const info = document.createElement("div");
    info.className = "min-w-0 flex-1";
    const rowTop = document.createElement("div");
    rowTop.className = "flex items-center gap-1.5 flex-wrap";
    const nm = document.createElement("span");
    nm.className = "text-xs font-extrabold text-[#1C1917] truncate";
    nm.textContent = j.itemLabel || "Transaksi";
    const bdg = document.createElement("span");
    const isQris = j.metode === "qris" || j.metode === "qris-manual";
    bdg.className = isQris
      ? "px-1.5 py-0.5 rounded-md bg-[#EFF6FF] border border-[#BFDBFE] text-[#1D4ED8] text-[9px] font-extrabold uppercase"
      : "px-1.5 py-0.5 rounded-md bg-[#ECFDF5] border border-[#BBF7D0] text-[#15803D] text-[9px] font-extrabold uppercase";
    bdg.textContent = j.metode;
    rowTop.append(nm, bdg);

    const sub = document.createElement("p");
    sub.className = "text-[10px] font-semibold text-[#9C9488] mt-0.5";
    sub.textContent = `${j.waktu || formatTanggalWib(j.tgl)} · ${j.pencatat || "-"}`;
    info.append(rowTop, sub);

    const amt = document.createElement("span");
    amt.className = "text-xs font-extrabold font-mono text-[#15803D] shrink-0";
    amt.textContent = formatRupiah(j.total);

    const btns = document.createElement("div");
    btns.className = "flex gap-1.5 shrink-0";
    btns.appendChild(buatTombolIkon("printer", "Cetak ulang struk", "border-[#E5E1D8] bg-[#F7F6F2] hover:bg-[#F0EEE8] text-[#6B6459]", () => aksi.onReprint(j)));
    if (isAdmin) {
      btns.appendChild(buatTombolIkon("edit", "Edit transaksi", "border-[#E5E1D8] bg-[#F7F6F2] hover:bg-[#F0EEE8] text-[#6B6459]", () => aksi.onEditJual(j)));
      btns.appendChild(buatTombolIkon("trash", "Hapus transaksi", "border-[#FECACA] bg-[#FEF2F2] hover:bg-[#FEE2E2] text-[#DC2626]", () => aksi.onDelJual(j)));
    }
    card.append(info, amt, btns);
    wrap.appendChild(card);
  });
}

export function renderHistoryRekap(rekaps, isAdmin, aksi) {
  const wrap = document.getElementById("lap-rekap-list");
  wrap.innerHTML = "";
  if (!rekaps.length) { wrap.appendChild(buatPesanKosong("Tidak ada rekap tutup kasir pada periode ini.")); return; }

  rekaps.forEach((r) => {
    const card = document.createElement("div");
    card.className = "pos-card px-3.5 py-2.5 flex items-center justify-between gap-2.5";
    const info = document.createElement("div");
    info.className = "min-w-0 flex-1";
    const nm = document.createElement("p");
    nm.className = "text-xs font-extrabold text-[#1C1917] truncate";
    nm.textContent = r.ket || "Tutup kasir";
    const sub = document.createElement("p");
    sub.className = "text-[10px] font-semibold text-[#9C9488] mt-0.5";
    sub.textContent = `${formatTanggalWib(r.tgl)} · Laci ${formatRupiah(r.uang_fisik_laci)} · Livin ${formatRupiah(r.total_qris_livin)}`;
    info.append(nm, sub);

    const amt = document.createElement("span");
    amt.className = "text-xs font-extrabold font-mono text-[#B45309] shrink-0";
    amt.textContent = formatRupiah(r.omset_kotor);
    card.append(info, amt);

    if (isAdmin) {
      const btns = document.createElement("div");
      btns.className = "flex gap-1.5 shrink-0";
      btns.appendChild(buatTombolIkon("edit", "Edit rekap", "border-[#E5E1D8] bg-[#F7F6F2] hover:bg-[#F0EEE8] text-[#6B6459]", () => aksi.onEditRekap(r)));
      btns.appendChild(buatTombolIkon("trash", "Hapus rekap", "border-[#FECACA] bg-[#FEF2F2] hover:bg-[#FEE2E2] text-[#DC2626]", () => aksi.onDelRekap(r)));
      card.appendChild(btns);
    }
    wrap.appendChild(card);
  });
}

export function renderHistoryBeli(belis, isAdmin, aksi) {
  const wrap = document.getElementById("lap-beli-list");
  wrap.innerHTML = "";
  if (!belis.length) { wrap.appendChild(buatPesanKosong("Tidak ada pengeluaran pada periode ini.")); return; }

  belis.forEach((b) => {
    const card = document.createElement("div");
    card.className = "pos-card px-3.5 py-2.5 flex items-center justify-between gap-2.5";
    const info = document.createElement("div");
    info.className = "min-w-0 flex-1";
    const top = document.createElement("div");
    top.className = "flex items-center gap-1.5 flex-wrap";
    const nm = document.createElement("span");
    nm.className = "text-xs font-extrabold text-[#1C1917]";
    nm.textContent = b.ket;
    top.appendChild(nm);
    if (b.is_hutang) {
      const bdg = document.createElement("span");
      bdg.className = "px-1.5 py-0.5 rounded-md bg-[#FFFBEB] border border-[#FDE68A] text-[#B45309] text-[9px] font-extrabold";
      bdg.textContent = "HUTANG";
      top.appendChild(bdg);
    }
    const sub = document.createElement("p");
    sub.className = "text-[10px] font-semibold text-[#9C9488] mt-0.5";
    sub.textContent = `${formatTanggalWib(b.tgl)} · ${b.kat}`;
    info.append(top, sub);

    const amt = document.createElement("span");
    amt.className = "text-xs font-extrabold font-mono text-[#DC2626] shrink-0";
    amt.textContent = formatRupiah(b.nominal);
    card.append(info, amt);

    if (isAdmin) {
      const btns = document.createElement("div");
      btns.className = "flex gap-1.5 shrink-0";
      btns.appendChild(buatTombolIkon("edit", "Edit pengeluaran", "border-[#E5E1D8] bg-[#F7F6F2] hover:bg-[#F0EEE8] text-[#6B6459]", () => aksi.onEditBeli(b)));
      btns.appendChild(buatTombolIkon("trash", "Hapus pengeluaran", "border-[#FECACA] bg-[#FEF2F2] hover:bg-[#FEE2E2] text-[#DC2626]", () => aksi.onDelBeli(b)));
      card.appendChild(btns);
    }
    wrap.appendChild(card);
  });
}
