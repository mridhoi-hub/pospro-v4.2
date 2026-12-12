// Pengendali printer thermal Bluetooth universal (WebBluetooth ESC/POS 58mm/80mm) + fallback cetak sistem.
// Mendukung beragam merk: Epson, Star, Xprinter, Zjiang, Panda, Iware, Bixolon, VSC, Kassen, Codeshop, RPP, dll.

import { bersihkanTeksPrinter, cetakBrowserThermal, susunDataStruk, susunTeksStruk } from "/static/js/struk.js";
import { showToast } from "/static/js/utils.js";

// Daftar luas Service UUID BLE dari berbagai chipset & merk printer thermal eksternal
const THERMAL_SERVICE_UUIDS = [
  "000018f0-0000-1000-8000-00805f9b34fb", // Standar Printer BLE (RPP, Zjiang, Xprinter, Panda, Iware)
  "e7810a71-73ae-499d-8c15-faa9aef0c3f2", // Generic / Star / Bixolon BLE UART
  "49535343-fe7d-4ae5-8fa9-9fafd205e455", // ISSC / Microchip Transparent UART (VSC, Kassen, Gprinter)
  "0000ff00-0000-1000-8000-00805f9b34fb", // Printer serial bridge FF00
  "0000ffe0-0000-1000-8000-00805f9b34fb", // HM-10 / JDY / CC2541 BLE UART
  "0000fff0-0000-1000-8000-00805f9b34fb", // Printer bridge FFF0
  "0000ae30-0000-1000-8000-00805f9b34fb", // Cat / Pocket Thermal Printer AE30
  "0000af30-0000-1000-8000-00805f9b34fb", // Pocket Thermal Printer AF30
  "0000fee7-0000-1000-8000-00805f9b34fb", // Tencent / generic BLE printer
  "6e400001-b5a3-f393-e0a9-e50e24dcca9e", // Nordic UART Service (NUS)
  "bef8d6c9-9c21-4c9e-b632-bd58c1009f9f", // POS / Thermal Printer Service
  "00001101-0000-1000-8000-00805f9b34fb", // SPP UUID (beberapa printer dual-mode expose ini di GATT)
];

const IGNORED_SYSTEM_SERVICES = new Set([
  "00001800-0000-1000-8000-00805f9b34fb", // Generic Access
  "00001801-0000-1000-8000-00805f9b34fb", // Generic Attribute
  "0000180a-0000-1000-8000-00805f9b34fb", // Device Information
  "0000180f-0000-1000-8000-00805f9b34fb", // Battery Service
]);

let btDevice = null;
let btChar = null;
let btServiceUuid = "";

export function isBTConnected() {
  return Boolean(btChar && btDevice?.gatt?.connected);
}

function perbaruiUiBluetooth() {
  const aktif = isBTConnected();
  const nama = btDevice?.name || "Printer Eksternal";
  const btnHdr = document.getElementById("btBtn");
  const statusDot = document.getElementById("btStatusDot");
  if (btnHdr) {
    btnHdr.className = aktif
      ? "relative flex w-9 h-9 rounded-xl border border-[#86EFAC] bg-[#ECFDF5] text-[#15803D] items-center justify-center transition cursor-pointer"
      : "relative flex w-9 h-9 rounded-xl border border-[#E5E1D8] bg-white hover:bg-[#F0EEE8] text-[#6B6459] items-center justify-center transition cursor-pointer";
    btnHdr.title = aktif ? `Terhubung: ${nama}` : "Hubungkan Printer Bluetooth";
  }
  if (statusDot) {
    statusDot.classList.toggle("hidden", !aktif);
  }
  const infoEl = document.getElementById("btInfo");
  const subEl = document.getElementById("btSub");
  const connBtn = document.getElementById("btConnBtn");
  if (infoEl) infoEl.textContent = aktif ? nama : "Belum terhubung";
  if (subEl) {
    subEl.textContent = aktif
      ? `Siap cetak ESC/POS (${btServiceUuid.slice(4, 8).toUpperCase() || "BLE"})`
      : "Mendukung semua merk BLE (Epson, Xprinter, Zjiang, Panda, Iware, RPP, dll)";
  }
  if (connBtn) connBtn.textContent = aktif ? "PUTUS" : "HUBUNGKAN";
}

function pilihCharacteristicTerbaik(services) {
  const urutanPrioritas = new Map(THERMAL_SERVICE_UUIDS.map((u, i) => [u, i]));
  const kandidat = [];

  for (const svc of services) {
    const uuid = String(svc.uuid || "").toLowerCase();
    if (IGNORED_SYSTEM_SERVICES.has(uuid)) continue;
    const skorService = urutanPrioritas.has(uuid) ? urutanPrioritas.get(uuid) : 999;
    kandidat.push({ svc, uuid, skorService });
  }

  kandidat.sort((a, b) => a.skorService - b.skorService);
  return kandidat;
}

export function disconnectBT() {
  if (btDevice?.gatt?.connected) btDevice.gatt.disconnect();
  btChar = null;
  btServiceUuid = "";
  perbaruiUiBluetooth();
  showToast("Printer Bluetooth diputuskan", "info");
}

export async function connectBT() {
  if (!navigator.bluetooth) {
    showToast("WebBluetooth tidak tersedia di browser ini. Gunakan Chrome Android/Desktop atau tombol Print untuk Cetak Sistem.", "warning");
    return false;
  }
  try {
    showToast("Memindai semua perangkat printer Bluetooth...", "info");
    // acceptAllDevices: true memastikan SEMUA merk printer muncul tanpa filter nama
    btDevice = await navigator.bluetooth.requestDevice({
      acceptAllDevices: true,
      optionalServices: THERMAL_SERVICE_UUIDS,
    });
    const server = await btDevice.gatt.connect();
    const services = await server.getPrimaryServices();
    const terurut = pilihCharacteristicTerbaik(services);

    btChar = null;
    btServiceUuid = "";

    for (const item of terurut) {
      let chars = [];
      try {
        chars = await item.svc.getCharacteristics();
      } catch {
        continue;
      }
      // Prioritaskan writeWithoutResponse terlebih dahulu agar printer thermal cepat & tidak hang
      const chNoResp = chars.find((c) => c.properties.writeWithoutResponse);
      const chWrite = chars.find((c) => c.properties.write);
      if (chNoResp || chWrite) {
        btChar = chNoResp || chWrite;
        btServiceUuid = item.uuid;
        break;
      }
    }

    if (!btChar) {
      if (btDevice.gatt?.connected) btDevice.gatt.disconnect();
      showToast("Perangkat terhubung tetapi tidak memiliki layanan cetak BLE. Gunakan opsi Cetak Sistem.", "error");
      perbaruiUiBluetooth();
      return false;
    }

    btDevice.addEventListener("gattserverdisconnected", () => {
      btChar = null;
      btServiceUuid = "";
      perbaruiUiBluetooth();
      showToast("Koneksi printer Bluetooth terputus", "warning");
    });

    perbaruiUiBluetooth();
    showToast(`Printer "${btDevice.name || "Eksternal"}" terhubung!`, "success");
    return true;
  } catch (err) {
    if (err.name !== "NotFoundError") {
      showToast(`Gagal Bluetooth: ${err.message}`, "error");
    }
    return false;
  }
}

async function tulisKeCharacteristic(chunk) {
  if (!btChar) throw new Error("Printer belum terhubung");
  if (btChar.properties.writeWithoutResponse && typeof btChar.writeValueWithoutResponse === "function") {
    await btChar.writeValueWithoutResponse(chunk);
  } else if (btChar.properties.write && typeof btChar.writeValueWithResponse === "function") {
    await btChar.writeValueWithResponse(chunk);
  } else {
    await btChar.writeValue(chunk);
  }
}

async function kirimBuffer(bytes, profil = {}) {
  const fast = profil?.print_ble_mode === "fast";
  const chunkSize = fast ? 64 : 20;
  const delayMs = fast ? 10 : 22;

  for (let i = 0; i < bytes.length; i += chunkSize) {
    const slice = bytes.slice(i, i + chunkSize);
    await tulisKeCharacteristic(slice);
    await new Promise((r) => window.setTimeout(r, delayMs));
  }
}

function encodeAscii(teks) {
  const bersih = bersihkanTeksPrinter(teks);
  const out = new Uint8Array(bersih.length);
  for (let i = 0; i < bersih.length; i += 1) {
    out[i] = bersih.charCodeAt(i) & 0x7f;
  }
  return out;
}

class EscPosBuilder {
  constructor() {
    this.chunks = [];
  }
  raw(bytes) {
    this.chunks.push(new Uint8Array(bytes));
    return this;
  }
  init() {
    // ESC @ (Reset) + ESC t 0 (PC437 standard ASCII)
    return this.raw([0x1b, 0x40, 0x1b, 0x74, 0x00]);
  }
  align(mode) {
    // 0: left, 1: center, 2: right
    return this.raw([0x1b, 0x61, mode]);
  }
  bold(on) {
    return this.raw([0x1b, 0x45, on ? 0x01 : 0x00]);
  }
  font(size) {
    // small -> Font B (ESC M 1), medium -> Font A (ESC M 0), large -> Font A + double height untuk judul
    if (size === "small") return this.raw([0x1b, 0x4d, 0x01, 0x1d, 0x21, 0x00]);
    return this.raw([0x1b, 0x4d, 0x00, 0x1d, 0x21, 0x00]);
  }
  scale(doubleWidth, doubleHeight) {
    const val = (doubleWidth ? 0x10 : 0x00) | (doubleHeight ? 0x01 : 0x00);
    return this.raw([0x1d, 0x21, val]);
  }
  line(teks = "") {
    if (teks) this.chunks.push(encodeAscii(teks));
    return this.raw([0x0a]);
  }
  feed(baris = 3) {
    const n = Math.max(1, Math.min(8, Number(baris) || 3));
    return this.raw(new Array(n).fill(0x0a));
  }
  cut() {
    // GS V 66 0 (Feed & partial cut, aman diabaikan oleh printer tanpa cutter)
    return this.raw([0x1d, 0x56, 0x42, 0x00]);
  }
  build() {
    const total = this.chunks.reduce((s, c) => s + c.length, 0);
    const merged = new Uint8Array(total);
    let offset = 0;
    for (const c of this.chunks) {
      merged.set(c, offset);
      offset += c.length;
    }
    return merged;
  }
}

export async function printBT(trx, profil = {}) {
  if (!isBTConnected()) {
    const teks = susunTeksStruk(trx, profil);
    showToast("Printer Bluetooth belum terhubung — membuka dialog cetak sistem.", "info");
    cetakBrowserThermal(teks, profil);
    return;
  }

  const p = profil || {};
  const d = susunDataStruk(trx, p, { ascii: true });
  const fontOpt = p.print_font || "medium";
  const feedLines = Math.max(1, Math.min(8, Number(p.print_feed) || 3));
  const useAutocut = p.print_autocut !== false;

  try {
    const b = new EscPosBuilder();
    b.init();
    b.font(fontOpt);

    // Header Toko (tengah, bold, sedikit diperbesar jika cukup lebar)
    b.align(1).bold(true);
    if (d.headerTitle.length <= Math.floor(d.lebar / 2)) {
      b.scale(true, true).line(d.headerTitle).scale(false, false);
    } else if (fontOpt === "large") {
      b.scale(false, true).line(d.headerTitle).scale(false, false);
    } else {
      b.line(d.headerTitle);
    }
    b.bold(false);
    d.headerSub.forEach((l) => b.line(l));

    // Meta Transaksi
    b.align(0);
    b.line(d.garisTebal);
    d.metaLines.forEach((l) => b.line(l));
    if (d.metaLines.length) b.line(d.garisTipis);

    // Daftar Item
    d.itemEntries.forEach((it) => {
      b.bold(true);
      it.namaLines.forEach((l) => b.line(l));
      b.bold(false);
      b.line(it.detailLine);
      it.noteLines.forEach((l) => b.line(l));
    });

    // Ringkasan Total & Pembayaran
    b.line(d.garisTebal);
    d.summaryLines.forEach((l, idx) => {
      if (idx === 0) {
        b.bold(true);
        if (fontOpt === "large") b.scale(false, true);
        b.line(l);
        if (fontOpt === "large") b.scale(false, false);
        b.bold(false);
      } else {
        b.line(l);
      }
    });
    b.line(d.garisTebal);

    // Footer Ucapan
    b.align(1);
    d.footerLines.forEach((l) => b.line(l));
    b.feed(feedLines);
    if (useAutocut) b.cut();

    await kirimBuffer(b.build(), p);
    showToast("Struk berhasil dicetak!", "success");
  } catch (err) {
    showToast(`Gagal cetak Bluetooth: ${err.message}`, "error");
  }
}

export async function testPrintBT(profil = {}) {
  const sampleTrx = {
    id: "TEST0001",
    waktu: new Date().toLocaleString("id-ID", { timeZone: "Asia/Jakarta" }),
    pencatat: btDevice?.name || "Admin",
    metode: "tunai",
    total: 35000,
    bayar: 50000,
    kembalian: 15000,
    items: [
      { nama: "Mie Ayam Spesial", qty: 2, harga: 15000, subtotal: 30000, notes: "Pedas sedang" },
      { nama: "Es Teh Manis", qty: 1, harga: 5000, subtotal: 5000, notes: "" },
    ],
  };
  await printBT(sampleTrx, profil);
}

window.printBT = printBT;
window.isBTConnected = isBTConnected;
window.testPrintBT = testPrintBT;

document.getElementById("btBtn")?.addEventListener("click", () => {
  if (isBTConnected()) disconnectBT();
  else connectBT();
});

perbaruiUiBluetooth();
