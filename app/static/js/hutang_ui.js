// Komponen DOM untuk ringkasan berjalan dan kartu catatan Hutang/Piutang.
// Diimpor oleh static/js/hutang.js.

import { buatIkon } from "/static/js/icons.js";
import { formatRupiah, formatTanggalWib } from "/static/js/utils.js";

const LABEL_STATUS = {
  belum_lunas: ["Belum Lunas", "bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]"],
  sebagian: ["Sebagian", "bg-[#EFF6FF] text-[#1D4ED8] border-[#BFDBFE]"],
  terlambat: ["Terlambat", "bg-[#FEF2F2] text-[#DC2626] border-[#FECACA]"],
  lunas: ["Lunas", "bg-[#ECFDF5] text-[#15803D] border-[#BBF7D0]"],
};

export function renderRingkasanBerjalan(ring) {
  document.getElementById("sum-piutang-total").textContent = formatRupiah(ring.piutang_berjalan_total);
  document.getElementById("sum-piutang-meta").textContent = `${ring.piutang_berjalan_jumlah} catatan aktif`;
  const pLate = document.getElementById("sum-piutang-late");
  pLate.classList.toggle("hidden", !ring.piutang_terlambat_jumlah);
  pLate.textContent = `${ring.piutang_terlambat_jumlah} terlambat`;

  document.getElementById("sum-hutang-total").textContent = formatRupiah(ring.hutang_berjalan_total);
  document.getElementById("sum-hutang-meta").textContent = `${ring.hutang_berjalan_jumlah} catatan aktif`;
  const hLate = document.getElementById("sum-hutang-late");
  hLate.classList.toggle("hidden", !ring.hutang_terlambat_jumlah);
  hLate.textContent = `${ring.hutang_terlambat_jumlah} terlambat`;
}

export function buatKartuCatatan(item, opsi) {
  const { isAdmin, onCicilan, onBukti, onEdit, onDelete } = opsi;
  const jenis = item._jenis;
  const terlambat = item.status === "terlambat";
  const card = document.createElement("div");
  card.className = terlambat
    ? "bg-[#FEF2F2]/70 rounded-2xl border-2 border-[#FECACA] p-3.5 sm:p-4 space-y-2.5 shadow-sm"
    : "pos-card p-3.5 sm:p-4 space-y-2.5";

  const head = document.createElement("div");
  head.className = "flex items-start justify-between gap-2.5";
  const left = document.createElement("div");
  left.className = "min-w-0 flex-1";

  const titleRow = document.createElement("div");
  titleRow.className = "flex items-center gap-1.5 flex-wrap";

  const ic = buatIkon(jenis === "hutang" ? "receipt" : "book-open", `w-3.5 h-3.5 ${jenis === "hutang" ? "text-[#C84B24]" : "text-[#1D4ED8]"}`);
  const nm = document.createElement("span");
  nm.className = "text-sm font-extrabold text-[#1C1917]";
  nm.textContent = item.nama_pihak;

  const [stLabel, stCls] = LABEL_STATUS[item.status] || LABEL_STATUS.belum_lunas;
  const badge = document.createElement("span");
  badge.className = `px-2 py-0.5 rounded-full border text-[10px] font-extrabold ${stCls}`;
  badge.textContent = stLabel;
  titleRow.append(ic, nm, badge);

  const meta = document.createElement("p");
  meta.className = "text-[11px] font-semibold text-[#6B6459] mt-0.5";
  const tempoTxt = item.jatuh_tempo ? ` · Tempo ${formatTanggalWib(item.jatuh_tempo)}` : "";
  meta.textContent = `${formatTanggalWib(item.tanggal)}${tempoTxt}${item.keterangan ? ` · ${item.keterangan}` : ""}`;
  left.append(titleRow, meta);

  const nomWrap = document.createElement("div");
  nomWrap.className = "text-right shrink-0";
  const sisaEl = document.createElement("div");
  sisaEl.className = `text-sm font-extrabold font-mono ${terlambat ? "text-[#DC2626]" : "text-[#1C1917]"}`;
  sisaEl.textContent = item.status === "lunas" ? formatRupiah(item.nominal_awal) : `Sisa ${formatRupiah(item.sisa)}`;
  const awalEl = document.createElement("div");
  awalEl.className = "text-[10px] font-semibold text-[#9C9488] font-mono";
  awalEl.textContent = `Awal ${formatRupiah(item.nominal_awal)} · Bayar ${formatRupiah(item.total_bayar)}`;
  nomWrap.append(sisaEl, awalEl);
  head.append(left, nomWrap);

  // Progress bar pembayaran
  const persen = item.nominal_awal > 0 ? Math.min(100, Math.round((item.total_bayar / item.nominal_awal) * 100)) : 0;
  const progBg = document.createElement("div");
  progBg.className = "h-1.5 rounded-full bg-[#F0EEE8] overflow-hidden";
  const progFill = document.createElement("div");
  progFill.className = `h-full rounded-full transition-all ${item.status === "lunas" ? "bg-[#15803D]" : terlambat ? "bg-[#DC2626]" : "bg-[#C84B24]"}`;
  progFill.style.width = `${persen}%`;
  progBg.appendChild(progFill);

  const aksi = document.createElement("div");
  aksi.className = "flex items-center justify-between gap-2 pt-1.5 border-t border-[#E5E1D8]/70 flex-wrap";
  const btnGroup = document.createElement("div");
  btnGroup.className = "flex gap-1.5 flex-wrap";

  if (item.status !== "lunas") {
    const btnBayar = document.createElement("button");
    btnBayar.type = "button";
    btnBayar.className = "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#15803D] hover:bg-[#166534] text-white text-[11px] font-extrabold shadow-xs transition cursor-pointer";
    btnBayar.appendChild(buatIkon("banknote", "w-3.5 h-3.5"));
    const lblBayar = document.createElement("span");
    lblBayar.textContent = "Bayar Cicilan";
    btnBayar.appendChild(lblBayar);
    btnBayar.addEventListener("click", () => onCicilan(jenis, item));
    btnGroup.appendChild(btnBayar);
  }
  if (item.pembayaran && item.pembayaran.length) {
    const btnBukti = document.createElement("button");
    btnBukti.type = "button";
    btnBukti.className = "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-[#E5E1D8] bg-[#F7F6F2] hover:bg-[#F0EEE8] text-[#1C1917] text-[11px] font-extrabold transition cursor-pointer";
    btnBukti.appendChild(buatIkon("receipt", "w-3.5 h-3.5 text-[#6B6459]"));
    const lblBukti = document.createElement("span");
    lblBukti.textContent = `Bukti (${item.pembayaran.length}×)`;
    btnBukti.appendChild(lblBukti);
    btnBukti.addEventListener("click", () => onBukti(jenis, item));
    btnGroup.appendChild(btnBukti);
  }
  aksi.appendChild(btnGroup);

  if (isAdmin) {
    const adm = document.createElement("div");
    adm.className = "flex gap-1.5";
    const btnEdit = document.createElement("button");
    btnEdit.type = "button";
    btnEdit.title = "Edit catatan";
    btnEdit.className = "w-7 h-7 rounded-lg border border-[#E5E1D8] bg-[#F7F6F2] hover:bg-[#F0EEE8] text-[#6B6459] flex items-center justify-center transition cursor-pointer";
    btnEdit.appendChild(buatIkon("edit", "w-3.5 h-3.5"));
    btnEdit.addEventListener("click", () => onEdit(jenis, item));
    const btnDel = document.createElement("button");
    btnDel.type = "button";
    btnDel.title = "Hapus catatan";
    btnDel.className = "w-7 h-7 rounded-lg border border-[#FECACA] bg-[#FEF2F2] hover:bg-[#FEE2E2] text-[#DC2626] flex items-center justify-center transition cursor-pointer";
    btnDel.appendChild(buatIkon("trash", "w-3.5 h-3.5"));
    btnDel.addEventListener("click", () => onDelete(jenis, item));
    adm.append(btnEdit, btnDel);
    aksi.appendChild(adm);
  }

  card.append(head, progBg, aksi);
  return card;
}
