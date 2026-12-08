export type CartItem = {
  id: string;
  gameSlug: string;
  gameName: string;
  label: string;
  price: number;
};

const KEY = "taj-donator-cart";

export function readCart(): CartItem[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = localStorage.getItem(KEY);
    const parsed = raw ? (JSON.parse(raw) as CartItem[]) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function writeCart(items: CartItem[]): CartItem[] {
  localStorage.setItem(KEY, JSON.stringify(items));
  window.dispatchEvent(new Event("taj-cart"));
  return items;
}

export function addCart(item: CartItem): CartItem[] {
  const items = readCart();
  if (!items.some((row) => row.id === item.id)) items.unshift(item);
  return writeCart(items);
}

export function removeCart(id: string): CartItem[] {
  return writeCart(readCart().filter((row) => row.id !== id));
}
