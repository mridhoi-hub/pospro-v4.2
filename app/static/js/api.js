// Pembungkus terpusat seluruh panggilan fetch ke backend FastAPI.
// Diimpor oleh auth.js, login_page.js, users.js, dan modul halaman lain.

let penyediaToken = async () => null;

export function daftarkanPenyediaToken(fn) {
  penyediaToken = fn;
}

export async function apiRequest(path, options = {}) {
  const {
    method = "GET",
    body = null,
    pakaiAuth = true,
  } = options;

  const headers = { "Content-Type": "application/json" };
  if (pakaiAuth) {
    const token = await penyediaToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
  }

  const config = { method, headers };
  if (body !== null) {
    config.body = JSON.stringify(body);
  }

  const res = await fetch(path, config);
  const contentType = res.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await res.json()
    : { detail: await res.text() };

  if (!res.ok) {
    const err = new Error(data.detail || `Permintaan gagal (${res.status})`);
    err.status = res.status;
    err.data = data;
    throw err;
  }

  return data;
}

export async function downloadApiCsv(path, filename) {
  const headers = {};
  const token = await penyediaToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const res = await fetch(path, { headers });
  if (!res.ok) {
    throw new Error(`Gagal mengunduh CSV (${res.status})`);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
