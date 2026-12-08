const KEY = "taj-donator-guest";

export function guestNo(): string {
  if (typeof window === "undefined") return "";
  const saved = localStorage.getItem(KEY);
  if (saved) return saved;
  const next = String(10000 + Math.floor(Math.random() * 90000));
  localStorage.setItem(KEY, next);
  return next;
}
