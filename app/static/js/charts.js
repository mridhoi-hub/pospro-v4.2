// Mesin 5 grafik Chart.js (omset, trx, metode, menu terlaris top 10, jam sibuk).
// Diimpor oleh static/js/report.js.

import { formatRupiah } from "/static/js/utils.js";

let chartInstance = null;

function opsiGrafik(yLabel, stacked = false) {
  const pakaiRp = yLabel.includes("Rp");
  return {
    responsive: true,
    maintainAspectRatio: true,
    interaction: { mode: "index", intersect: false },
    plugins: {
      legend: { display: stacked, position: "bottom", labels: { boxWidth: 10, usePointStyle: true, font: { family: "Plus Jakarta Sans", size: 11, weight: "600" } } },
      tooltip: {
        backgroundColor: "#1C1917",
        padding: 10,
        cornerRadius: 10,
        titleFont: { family: "Plus Jakarta Sans", size: 11, weight: "700" },
        bodyFont: { family: "JetBrains Mono", size: 11, weight: "600" },
        callbacks: {
          label: (ctx) => ` ${ctx.dataset.label}: ${pakaiRp ? formatRupiah(ctx.parsed.y) : ctx.parsed.y}`,
        },
      },
    },
    scales: {
      x: { stacked, grid: { display: false }, ticks: { color: "#9C9488", font: { size: 10 }, maxRotation: 45 } },
      y: {
        stacked,
        grid: { color: "rgba(28,25,23,0.05)" },
        ticks: {
          color: "#9C9488",
          font: { size: 10 },
          callback: (v) => (pakaiRp ? (v >= 1_000_000 ? `${(v / 1_000_000).toFixed(1)}jt` : v >= 1000 ? `${Math.round(v / 1000)}rb` : v) : v),
        },
      },
    },
  };
}

function kelompokkanBucket(juals, dari, sampai) {
  const diffHari = Math.max(1, Math.ceil((new Date(`${sampai}T23:59:59`) - new Date(`${dari}T00:00:00`)) / 86400000));
  const perJam = diffHari <= 1;
  const buckets = {};
  if (perJam) {
    for (let h = 0; h < 24; h += 1) buckets[`${String(h).padStart(2, "0")}:00`] = { omset: 0, trx: 0, cash: 0, qris: 0 };
  }
  juals.forEach((j) => {
    const key = perJam ? `${String(j.jam_wib).padStart(2, "0")}:00` : j.tgl;
    if (!buckets[key]) buckets[key] = { omset: 0, trx: 0, cash: 0, qris: 0 };
    buckets[key].omset += j.total;
    buckets[key].trx += 1;
    if (j.metode === "qris" || j.metode === "qris-manual") buckets[key].qris += j.total;
    else buckets[key].cash += j.total;
  });
  const keys = Object.keys(buckets).sort();
  const labels = keys.map((k) => (perJam ? k : `${k.slice(8)}/${k.slice(5, 7)}`));
  return { keys, labels, buckets };
}

function renderMenuTerlaris(menuList, container) {
  container.innerHTML = "";
  if (!menuList.length) {
    const p = document.createElement("div");
    p.className = "pos-card p-6 text-center text-xs font-bold text-[#9C9488]";
    p.textContent = "Belum ada penjualan menu pada periode ini.";
    container.appendChild(p);
    return;
  }
  const rankStyles = [
    "bg-[#FEF3C7] text-[#B45309] border-[#FDE68A]",
    "bg-[#F1F5F9] text-[#475569] border-[#CBD5E1]",
    "bg-[#FFEDD5] text-[#C2410C] border-[#FED7AA]",
  ];
  const maxQty = menuList[0].qty || 1;
  menuList.forEach((m, idx) => {
    const row = document.createElement("div");
    row.className = "pos-card px-3.5 py-2.5 flex items-center gap-3";

    const rank = document.createElement("div");
    rank.className = idx < 3
      ? `w-7 h-7 rounded-lg border text-[11px] font-extrabold font-mono flex items-center justify-center shrink-0 ${rankStyles[idx]}`
      : "w-7 h-7 rounded-lg bg-[#F7F6F2] text-[#6B6459] text-[11px] font-extrabold font-mono flex items-center justify-center shrink-0";
    rank.textContent = `#${idx + 1}`;

    const ikon = document.createElement("div");
    ikon.className = "w-9 h-9 rounded-xl bg-[#F7F6F2] border border-[#E5E1D8] flex items-center justify-center text-lg shrink-0";
    ikon.textContent = m.ikon || "🍽️";

    const mid = document.createElement("div");
    mid.className = "flex-1 min-w-0";
    const nm = document.createElement("p");
    nm.className = "text-xs font-extrabold text-[#1C1917] truncate";
    nm.textContent = m.nama;
    const barBg = document.createElement("div");
    barBg.className = "h-1.5 rounded-full bg-[#F0EEE8] overflow-hidden mt-1";
    const barFill = document.createElement("div");
    barFill.className = "h-full bg-[#C84B24] rounded-full";
    barFill.style.width = `${Math.round((m.qty / maxQty) * 100)}%`;
    barBg.appendChild(barFill);
    const sub = document.createElement("p");
    sub.className = "text-[10px] font-semibold text-[#9C9488] mt-0.5";
    sub.textContent = `${m.qty} porsi terjual`;
    mid.append(nm, barBg, sub);

    const val = document.createElement("span");
    val.className = "text-xs font-extrabold font-mono text-[#15803D] shrink-0";
    val.textContent = formatRupiah(m.omset);
    row.append(rank, ikon, mid, val);
    container.appendChild(row);
  });
}

export function renderGrafikLaporan(tab, data) {
  const canvas = document.getElementById("main-chart");
  const chartCard = document.getElementById("chart-card");
  const emptyEl = document.getElementById("chart-empty");
  const menuWrap = document.getElementById("menu-terlaris-wrap");
  if (chartInstance) { chartInstance.destroy(); chartInstance = null; }

  if (tab === "menu") {
    chartCard.classList.add("hidden");
    menuWrap.classList.remove("hidden");
    renderMenuTerlaris(data.menu_terlaris || [], menuWrap);
    return;
  }

  chartCard.classList.remove("hidden");
  menuWrap.classList.add("hidden");
  if (!data.juals.length || typeof window.Chart === "undefined") {
    canvas.classList.add("hidden");
    emptyEl.classList.remove("hidden");
    return;
  }
  canvas.classList.remove("hidden");
  emptyEl.classList.add("hidden");

  if (tab === "jam") {
    const jamData = data.jam_sibuk_omset || new Array(24).fill(0);
    const maxVal = Math.max(...jamData, 1);
    chartInstance = new window.Chart(canvas, {
      type: "bar",
      data: {
        labels: Array.from({ length: 24 }, (_, h) => `${String(h).padStart(2, "0")}:00`),
        datasets: [{
          label: "Omset per Jam",
          data: jamData,
          backgroundColor: jamData.map((v) => {
            const ratio = v / maxVal;
            return ratio > 0.7 ? "rgba(200,75,36,0.88)" : ratio > 0.4 ? "rgba(217,119,6,0.75)" : "rgba(200,75,36,0.3)";
          }),
          borderRadius: 6,
        }],
      },
      options: opsiGrafik("Omset per Jam (Rp)"),
    });
    return;
  }

  const { keys, labels, buckets } = kelompokkanBucket(data.juals, data.ringkasan.dari, data.ringkasan.sampai);
  let datasets = [];
  let yLabel = "Omset (Rp)";
  if (tab === "omset") {
    datasets = [{ label: "Omset", data: keys.map((k) => buckets[k].omset), backgroundColor: "rgba(200,75,36,0.78)", borderColor: "#C84B24", borderWidth: 1.5, borderRadius: 6 }];
  } else if (tab === "trx") {
    yLabel = "Jumlah Transaksi";
    datasets = [{ label: "Transaksi", data: keys.map((k) => buckets[k].trx), backgroundColor: "rgba(29,78,216,0.75)", borderColor: "#1D4ED8", borderWidth: 1.5, borderRadius: 6 }];
  } else {
    datasets = [
      { label: "Cash", data: keys.map((k) => buckets[k].cash), backgroundColor: "rgba(21,128,61,0.78)", borderColor: "#15803D", borderWidth: 1.5, borderRadius: 4 },
      { label: "QRIS", data: keys.map((k) => buckets[k].qris), backgroundColor: "rgba(29,78,216,0.68)", borderColor: "#1D4ED8", borderWidth: 1.5, borderRadius: 4 },
    ];
  }
  chartInstance = new window.Chart(canvas, { type: "bar", data: { labels, datasets }, options: opsiGrafik(yLabel, tab === "metode") });
}
