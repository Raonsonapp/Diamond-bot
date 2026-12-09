/**
 * Single source of truth for customer data: the TAJ DONATOR bot API.
 * Route API calls through the storefront origin. This keeps the signed
 * HttpOnly session cookie first-party on mobile browsers, which commonly
 * block third-party cookies for a Vercel -> Hugging Face cross-site request.
 */
import type { Order } from "@/lib/orders";
import type { LedgerRow } from "@/lib/wallet";

// Vercel rewrites /api/v1/* to the private Hugging Face Space API.
// Keep this same-origin so browser session cookies are not third-party.
export const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") || "";

export type ApiUser = {
  telegram_user_id: number;
  username: string | null;
  name: string | null;
  phone: string | null;
  wallet_balance_somoni: number;
  currency: "TJS";
};

export type Topup = {
  request_id: number;
  amount_somoni: number;
  bank: "dc" | "alif";
  status: string;
  proof_submitted: boolean;
  payment_url: string | null;
  receiving_card_number: string | null;
  created_at: string | null;
};

async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(`${API_BASE}/api/v1${path}`, {
    ...init,
    headers,
    credentials: "same-origin",
    cache: "no-store",
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = typeof data?.error === "string" ? data.error : "api_request_failed";
    throw new Error(error);
  }
  return data as T;
}

export const apiGetMe = () => api<ApiUser>("/me");

export type FFDeviceSettings = {
  device_model: string;
  ram_gb: number | null;
  storage_gb: number | null;
  refresh_rate_hz: number | null;
  graphics: "smooth" | "standard" | "high";
  frame_rate: "normal" | "high" | "ultra";
  battery_mode: "performance" | "balanced" | "saving";
  updated_at?: string | null;
};
export async function apiGetFFSettings(): Promise<FFDeviceSettings | null> {
  const data = await api<{ settings: FFDeviceSettings | null }>("/me/ff-settings");
  return data.settings;
}
export async function apiSaveFFSettings(settings: FFDeviceSettings): Promise<void> {
  await api("/me/ff-settings", { method: "PUT", body: JSON.stringify(settings) });
}

export async function apiGetBalance(): Promise<number> {
  const user = await apiGetMe();
  return Number(user.wallet_balance_somoni || 0);
}
export async function apiGetName(): Promise<string> {
  try { return (await apiGetMe()).name || ""; } catch { return ""; }
}
export async function apiSaveName(name: string): Promise<void> {
  await api("/profile", { method: "PUT", body: JSON.stringify({ name: name.trim().slice(0, 32) }) });
}
export async function apiGetPhone(): Promise<string> {
  try { return (await apiGetMe()).phone || ""; } catch { return ""; }
}
export async function apiSavePhone(_phone: string): Promise<void> {
  throw new Error("Рақами телефон танҳо ҳангоми бақайдгирии тасдиқшуда сабт мешавад.");
}
export async function apiGetLedger(): Promise<LedgerRow[]> {
  try {
    const data = await api<{ transactions: Array<{ id: number; amount_somoni: number; kind: string; note: string | null; created_at: string | null }> }>("/wallet/transactions");
    return data.transactions.map((row) => ({
      id: String(row.id),
      amount: Number(row.amount_somoni),
      label: row.note || row.kind,
      at: row.created_at || "",
    }));
  } catch { return []; }
}
export async function apiGetOrders(): Promise<Order[]> {
  try {
    const data = await api<{ orders: Array<{ order_id: number; product: string; recipient: string; amount_somoni: number; status: string; created_at: string | null }> }>("/orders");
    return data.orders.map((row) => ({
      id: String(row.order_id),
      gameName: row.product,
      gameSlug: "freefire",
      packLabel: row.product,
      playerId: row.recipient,
      nickname: row.recipient,
      price: Number(row.amount_somoni),
      method: "alif",
      createdAt: row.created_at || "",
    } as Order));
  } catch { return []; }
}
export async function apiGetTopups(): Promise<Topup[]> {
  const data = await api<{ topups: Topup[] }>("/wallet/topups");
  return data.topups;
}
export async function apiCreateTopup(amount: number, bank: "dc" | "alif") {
  return api<{ request_id: number; amount_somoni: number; bank: string; payment_url: string | null; receiving_card_number: string | null; instructions: string }>("/wallet/topups", {
    method: "POST", body: JSON.stringify({ amount_somoni: amount, bank }),
  });
}
export async function apiCancelTopup(requestId: number) {
  return api<{ ok: boolean; request_id: number; status: string }>(`/wallet/topups/${requestId}/cancel`, { method: "POST", body: JSON.stringify({}) });
}
export async function apiSubmitTopupProof(requestId: number, receipt: File) {
  const form = new FormData();
  form.append("receipt", receipt);
  return api<{ ok: boolean; request_id: number; status: string }>(`/wallet/topups/${requestId}/proof`, {
    method: "POST", body: form,
  });
}
export async function apiCreateWalletOrder(productId: number, recipient: string, idempotencyKey: string) {
  return api<{ order_id: number; status: string; charged_somoni: number }>("/orders", {
    method: "POST",
    headers: { "Idempotency-Key": idempotencyKey },
    body: JSON.stringify({ product_id: productId, recipient }),
  });
}
export async function apiTopUp(_amount: number, _label: string): Promise<number> {
  throw new Error("Барои пур кардани баланс дархости пардохти сервериро истифода баред.");
}
export async function apiPay(_amount: number, _label: string): Promise<{ ok: boolean; balance: number }> {
  throw new Error("Пардохт танҳо тавассути API-и сервер иҷозат аст.");
}
export async function apiSaveOrder(_order: Order): Promise<Order[]> {
  throw new Error("Фармоиш бояд дар сервер сохта шавад.");
}
export function apiClearDevice(): void {
  if (typeof window === "undefined") return;
  for (const key of ["taj-donator-name", "taj-donator-phone", "taj-donator-guest", "taj-donator-balance", "taj-donator-ledger", "taj-donator-orders", "taj-donator-cart", "taj-finger"]) localStorage.removeItem(key);
}
