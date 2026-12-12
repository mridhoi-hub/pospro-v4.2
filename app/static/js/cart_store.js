// Penyimpanan sementara keranjang aktif di tab browser agar Menu dan Kasir tetap sinkron.
// Diimpor oleh menu.js dan cart.js (draft antar-perangkat tetap di kp_draft Firestore).

const CART_KEY = "kp_cart_v4";
const ACTIVE_DRAFT_KEY = "kp_active_draft_id_v4";

export function loadCart() {
  try {
    const raw = sessionStorage.getItem(CART_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveCart(items) {
  sessionStorage.setItem(CART_KEY, JSON.stringify(items || []));
}

export function clearCartStore() {
  sessionStorage.removeItem(CART_KEY);
  sessionStorage.removeItem(ACTIVE_DRAFT_KEY);
}

export function setActiveDraftId(draftId) {
  if (draftId) {
    sessionStorage.setItem(ACTIVE_DRAFT_KEY, draftId);
  } else {
    sessionStorage.removeItem(ACTIVE_DRAFT_KEY);
  }
}

export function getActiveDraftId() {
  return sessionStorage.getItem(ACTIVE_DRAFT_KEY) || null;
}

export function tambahKeCart(menuItem) {
  const cart = loadCart();
  const idx = cart.findIndex((c) => c.menu_id === menuItem.id);
  if (idx >= 0) {
    cart[idx].qty += 1;
  } else {
    cart.push({
      menu_id: menuItem.id,
      ikon: menuItem.ikon || "🍽️",
      nama: menuItem.nama,
      harga: Number(menuItem.harga) || 0,
      qty: 1,
      notes: "",
    });
  }
  saveCart(cart);
  return cart;
}

export function hitungRingkasanCart(cart) {
  let qty = 0;
  let total = 0;
  (cart || []).forEach((item) => {
    qty += Number(item.qty) || 0;
    total += (Number(item.harga) || 0) * (Number(item.qty) || 0);
  });
  return { qty, total };
}
