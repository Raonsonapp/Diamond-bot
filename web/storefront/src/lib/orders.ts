export type PayMethod = "alif" | "eskhata" | "dcity" | "spitamen";

export type Order = {
  id: string;
  gameSlug: string;
  gameName: string;
  packLabel: string;
  price: number;
  playerId: string;
  nickname: string;
  zone?: string;
  server?: string;
  method: PayMethod;
  createdAt: string;
};

const KEY = "taj-donator-orders";

export function loadOrders(): Order[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as Order[];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveOrder(order: Order): Order[] {
  const next = [order, ...loadOrders()].slice(0, 40);
  localStorage.setItem(KEY, JSON.stringify(next));
  return next;
}

export function makeOrderId(): string {
  const n = Math.floor(100000 + Math.random() * 900000);
  return `TD-${n}`;
}

export function money(value: number): string {
  return new Intl.NumberFormat("ru-RU").format(value);
}
