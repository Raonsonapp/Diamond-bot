import { loadOrders, saveOrder, type Order } from "@/lib/orders";
import { applyAmount, readBalance, readLedger, type LedgerRow } from "@/lib/wallet";

/**
 * Screens talk only to this file.
 * It stores data on this device today.
 * Point API_BASE at your server and replace each function body with fetch()
 * when you connect payments, nick lookup, and accounts.
 */
export const API_BASE = "";

export async function apiGetBalance(): Promise<number> {
  return readBalance();
}

export async function apiTopUp(amount: number, label: string): Promise<number> {
  return applyAmount(amount, label).balance;
}

export async function apiPay(amount: number, label: string): Promise<{ ok: boolean; balance: number }> {
  return applyAmount(-Math.abs(amount), label);
}

export async function apiGetLedger(): Promise<LedgerRow[]> {
  return readLedger();
}

export async function apiGetOrders(): Promise<Order[]> {
  return loadOrders();
}

export async function apiSaveOrder(order: Order): Promise<Order[]> {
  return saveOrder(order);
}

const NAME_KEY = "taj-donator-name";
const PHONE_KEY = "taj-donator-phone";

export async function apiGetName(): Promise<string> {
  if (typeof window === "undefined") return "";
  return localStorage.getItem(NAME_KEY) ?? "";
}

export async function apiSaveName(name: string): Promise<void> {
  localStorage.setItem(NAME_KEY, name.trim().slice(0, 32));
}

export async function apiGetPhone(): Promise<string> {
  if (typeof window === "undefined") return "";
  return localStorage.getItem(PHONE_KEY) ?? "";
}

export async function apiSavePhone(phone: string): Promise<void> {
  const clean = phone.replace(/[^\d+]/g, "").slice(0, 16);
  if (clean.length < 7) {
    localStorage.removeItem(PHONE_KEY);
    return;
  }
  localStorage.setItem(PHONE_KEY, clean);
}

export function apiClearDevice(): void {
  if (typeof window === "undefined") return;
  for (const key of [
    "taj-donator-name",
    "taj-donator-phone",
    "taj-donator-guest",
    "taj-donator-balance",
    "taj-donator-ledger",
    "taj-donator-orders",
    "taj-donator-cart",
    "taj-finger",
  ]) {
    localStorage.removeItem(key);
  }
}
