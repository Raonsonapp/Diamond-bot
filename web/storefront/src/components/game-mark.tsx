import { Castle, Cloud, Crosshair, Flame, Radar, Send, Sparkles, Star, Sword, Target, type LucideIcon } from "lucide-react";

const MARK: Record<string, LucideIcon> = {
  freefire: Flame,
  ffid: Flame,
  pubg: Crosshair,
  mlbb: Sword,
  telegram: Send,
  standoff: Target,
  brawl: Star,
  coc: Castle,
  codm: Radar,
  steam: Cloud,
  genshin: Sparkles,
};

export function GameMark({ slug, size = "md" }: { slug: string; size?: "sm" | "md" | "lg" }) {
  const Icon = MARK[slug] ?? Sparkles;
  const box = size === "lg" ? "size-[4.5rem]" : size === "sm" ? "size-14" : "size-16";
  const glyph = size === "lg" ? "size-9" : size === "sm" ? "size-7" : "size-8";
  return (
    <span className={`glass-mark grid shrink-0 place-items-center text-fg ${box}`} aria-hidden="true">
      <Icon className={glyph} strokeWidth={1.75} />
    </span>
  );
}
