export type LedgerRow = {
  id: string;
  label: string;
  amount: number;
  at: string;
};

const BAL_KEY = "taj-donator-balance";
const LEDGER_KEY = "taj-donator-ledger";

function readJson<T>(key: string, fallback: T): T {
  if (typeof window === "undefined") return fallback;
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

export function readBalance(): number {
  if (typeof window === "undefined") return 0;
  const n = Number(localStorage.getItem(BAL_KEY) ?? "0");
  return Number.isFinite(n) ? n : 0;
}

export function readLedger(): LedgerRow[] {
  const rows = readJson<LedgerRow[]>(LEDGER_KEY, []);
  return Array.isArray(rows) ? rows : [];
}

export function applyAmount(delta: number, label: string): { ok: boolean; balance: number } {
  const current = readBalance();
  if (delta < 0 && current + delta < 0) return { ok: false, balance: current };
  const balance = Math.round(current + delta);
  localStorage.setItem(BAL_KEY, String(balance));
  const row: LedgerRow = {
    id: `L${Date.now()}`,
    label,
    amount: delta,
    at: new Date().toISOString(),
  };
  localStorage.setItem(LEDGER_KEY, JSON.stringify([row, ...readLedger()].slice(0, 40)));
  return { ok: true, balance };
}
