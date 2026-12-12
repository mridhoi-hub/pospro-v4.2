// Pengendali penyusunan struk profesional (58mm/80mm), salin, share, cetak Bluetooth & sistem.
// Diimpor oleh cart.js, calculator.js, report.js, atur.js, dan printer.js.

import { formatRupiah, showToast } from "/static/js/utils.js";

const LABEL_METODE = {
  tunai: "TUNAI",
  qris: "QRIS",
  "tunai-manual": "TUNAI (MANUAL)",
  "qris-manual": "QRIS (MANUAL)",
  tunai_laci: "TUNAI LACI",
  transfer: "TRANSFER BANK",
};

export function bersihkanTeksPrinter(teks) {
  return String(teks || "")
    .replace(/[—–]/g, "-")
    .replace(/×/g, "x")
    .replace(/[•·]/g, "*")
    .replace(/[“”]/g, '"')
    .replace(/[‘’]/g, "'")
    .replace(/[★☆]/g, "*")
    .replace(/[✓✅]/g, "OK")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^\x20-\x7E\n]/g, "")
    .replace(/\s+\n/g, "\n")
    .trim();
}

export function kolomStruk(profil = {}) {
  const lebar = profil?.print_lebar === "80" ? "80" : "58";
  const font = profil?.print_font || "medium";
  if (lebar === "80") {
    return font === "small" ? 48 : font === "large" ? 40 : 42;
  }
  return font === "small" ? 36 : 32;
}

export function bungkusTeks(teks, maksLebar) {
  const bersih = String(teks || "").trim();
  if (!bersih) return [];
  const hasil = [];
  for (const paragraf of bersih.split(/\r?\n/)) {
    const kata = paragraf.trim().split(/\s+/).filter(Boolean);
    if (!kata.length) continue;
    let baris = "";
    for (const k of kata) {
      if (!baris) {
        if (k.length <= maksLebar) {
          baris = k;
        } else {
          for (let i = 0; i < k.length; i += maksLebar) {
            const potong = k.slice(i, i + maksLebar);
            if (potong.length === maksLebar) hasil.push(potong);
            else baris = potong;
          }
        }
      } else if (baris.length + 1 + k.length <= maksLebar) {
        baris += ` ${k}`;
      } else {
        hasil.push(baris);
        baris = k.length <= maksLebar ? k : k.slice(0, maksLebar);
      }
    }
    if (baris) hasil.push(baris);
  }
  return hasil;
}

export function tengahTeks(teks, lebar) {
  return bungkusTeks(teks, lebar).map((line) => {
    const pad = Math.max(0, Math.floor((lebar - line.length) / 2));
    return " ".repeat(pad) + line;
  });
}

export function rataKiriKanan(kiri, kanan, lebar) {
  const k = String(kiri || "").trim();
  const r = String(kanan || "").trim();
  if (k.length + r.length + 1 <= lebar) {
    return `${k}${" ".repeat(lebar - k.length - r.length)}${r}`;
  }
  const potongKiri = k.slice(0, Math.max(1, lebar - r.length - 1));
  const sisa = Math.max(1, lebar - potongKiri.length - r.length);
  return `${potongKiri}${" ".repeat(sisa)}${r}`;
}

export function susunDataStruk(trx, profilStruk = {}, { ascii = false } = {}) {
  const p = profilStruk || {};
  const lebar = kolomStruk(p);
  const fmt = (val) => (ascii ? bersihkanTeksPrinter(val) : String(val || "").trim());

  const namaToko = fmt(p.logo || p.nama || "POSPRO WARUNG").toUpperCase();
  const subRaw = fmt(p.subheader || p.alamat || "");
  const footerRaw = fmt(p.footer || p.ucapan || "Terima kasih atas kunjungan Anda!");

  const metaLines = [];
  if (p.print_waktu !== false && trx.waktu) {
    metaLines.push(rataKiriKanan("Waktu", fmt(trx.waktu), lebar));
  }
  if (p.print_kasir !== false && trx.pencatat) {
    metaLines.push(rataKiriKanan("Kasir", fmt(trx.pencatat), lebar));
  }
  if (trx.id) {
    const kode = String(trx.id).slice(-8).toUpperCase();
    metaLines.push(rataKiriKanan("No. Struk", `#${kode}`, lebar));
  }

  const itemEntries = (trx.items || []).map((c) => {
    const qty = Number(c.qty) || 1;
    const harga = Number(c.harga) || 0;
    const subtotal = c.subtotal ?? harga * qty;
    const namaItem = fmt(c.nama || "Item");
    const detailKiri = `${qty} x ${formatRupiah(harga).replace("Rp ", "")}`;
    const detailKanan = formatRupiah(subtotal);
    const notes = p.print_notes !== false && c.notes ? fmt(c.notes) : "";
    return {
      namaLines: bungkusTeks(namaItem, lebar),
      detailLine: rataKiriKanan(`  ${detailKiri}`, detailKanan, lebar),
      noteLines: notes ? bungkusTeks(`* ${notes}`, lebar - 2).map((l) => `  ${l}`) : [],
    };
  });

  const metodeRaw = String(trx.metode || "tunai").toLowerCase();
  const isQris = metodeRaw === "qris" || metodeRaw === "qris-manual";
  const metodeLabel = LABEL_METODE[metodeRaw] || metodeRaw.toUpperCase();

  const summaryLines = [];
  summaryLines.push(rataKiriKanan("TOTAL", formatRupiah(trx.total), lebar));
  if (isQris) {
    if (p.print_metode !== false) {
      summaryLines.push(rataKiriKanan("METODE", metodeLabel, lebar));
      summaryLines.push(rataKiriKanan("STATUS", "LUNAS", lebar));
    }
  } else {
    summaryLines.push(rataKiriKanan("BAYAR", formatRupiah(trx.bayar), lebar));
    summaryLines.push(rataKiriKanan("KEMBALI", formatRupiah(trx.kembalian), lebar));
    if (p.print_metode !== false) {
      summaryLines.push(rataKiriKanan("METODE", metodeLabel, lebar));
    }
  }

  return {
    lebar,
    garisTipis: "-".repeat(lebar),
    garisTebal: "=".repeat(lebar),
    headerTitle: namaToko,
    headerSub: subRaw ? bungkusTeks(subRaw, lebar) : [],
    metaLines,
    itemEntries,
    summaryLines,
    footerLines: footerRaw ? bungkusTeks(footerRaw, lebar) : [],
  };
}

export function susunTeksStruk(trx, profilStruk = {}) {
  const d = susunDataStruk(trx, profilStruk, { ascii: false });
  const out = [
    ...tengahTeks(d.headerTitle, d.lebar),
    ...d.headerSub.flatMap((l) => tengahTeks(l, d.lebar)),
    d.garisTebal,
    ...d.metaLines,
  ];
  if (d.metaLines.length) out.push(d.garisTipis);

  d.itemEntries.forEach((it) => {
    out.push(...it.namaLines);
    out.push(it.detailLine);
    out.push(...it.noteLines);
  });

  out.push(d.garisTebal);
  out.push(...d.summaryLines);
  out.push(d.garisTebal);
  out.push(...d.footerLines.flatMap((l) => tengahTeks(l, d.lebar)));
  return out.join("\n");
}

export function cetakBrowserThermal(teks, profilStruk = {}) {
  const lebarMm = profilStruk?.print_lebar === "80" ? "80mm" : "58mm";
  const fontPx = profilStruk?.print_font === "small" ? "10px" : profilStruk?.print_font === "large" ? "13px" : "11px";

  const iframe = document.createElement("iframe");
  iframe.style.position = "fixed";
  iframe.style.right = "0";
  iframe.style.bottom = "0";
  iframe.style.width = "0";
  iframe.style.height = "0";
  iframe.style.border = "0";
  document.body.appendChild(iframe);

  const doc = iframe.contentWindow?.document;
  if (!doc) {
    iframe.remove();
    showToast("Gagal membuka dialog cetak browser", "error");
    return;
  }

  const escaped = String(teks || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");

  doc.open();
  doc.write(`<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Struk POSPro</title>
  <style>
    @page { size: ${lebarMm} auto; margin: 2mm; }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 4px;
      width: ${lebarMm};
      font-family: "JetBrains Mono", "Courier New", Courier, monospace;
      font-size: ${fontPx};
      line-height: 1.45;
      color: #000;
      background: #fff;
    }
    pre {
      margin: 0;
      white-space: pre-wrap;
      word-break: break-word;
      font-family: inherit;
      font-size: inherit;
    }
  </style>
</head>
<body><pre>${escaped}</pre></body>
</html>`);
  doc.close();

  window.setTimeout(() => {
    try {
      iframe.contentWindow.focus();
      iframe.contentWindow.print();
    } finally {
      window.setTimeout(() => iframe.remove(), 1500);
    }
  }, 150);
}

export function pasangEventStruk(getStateFn) {
  const modalStruk = document.getElementById("modal-struk");
  if (!modalStruk) return;

  document.getElementById("btn-struk-selesai")?.addEventListener("click", () => {
    modalStruk.classList.add("hidden");
  });

  document.getElementById("btn-struk-salin")?.addEventListener("click", async () => {
    const { lastStrukTxt } = getStateFn();
    await navigator.clipboard.writeText(lastStrukTxt || "");
    showToast("Struk disalin ke clipboard", "success");
  });

  document.getElementById("btn-struk-share")?.addEventListener("click", async () => {
    const { lastStrukTxt } = getStateFn();
    if (navigator.share) {
      await navigator.share({ title: "Struk POSPro", text: lastStrukTxt || "" });
    } else {
      await navigator.clipboard.writeText(lastStrukTxt || "");
      showToast("Struk disalin (Share tidak didukung browser ini)", "info");
    }
  });

  document.getElementById("btn-struk-print")?.addEventListener("click", () => {
    const { lastTrx, lastStrukTxt, profilStruk } = getStateFn();
    if (typeof window.printBT === "function" && window.isBTConnected?.() && lastTrx) {
      window.printBT(lastTrx, profilStruk);
    } else if (lastStrukTxt) {
      cetakBrowserThermal(lastStrukTxt, profilStruk);
    } else {
      showToast("Data struk belum siap", "warning");
    }
  });
}
