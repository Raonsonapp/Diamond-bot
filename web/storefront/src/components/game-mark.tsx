const LOGOS: Record<string, string> = {
  freefire: "https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Free_Fire.png",
  ffid: "https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Free_Fire.png",
  pubg: "https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Pubg_Mobile.png",
  mlbb: "https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Mobile_Legends.png",
  telegram: "https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Telegram_Stars.png",
  standoff: "https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Stand_off.png",
};

export function GameMark({ slug, size = "md" }: { slug: string; size?: "sm" | "md" | "lg" }) {
  const box = size === "lg" ? "size-20" : size === "sm" ? "size-[4.25rem]" : "size-[4.75rem]";
  return (
    <span className={`grid shrink-0 place-items-center overflow-hidden rounded-2xl ${box}`} aria-hidden="true">
      {LOGOS[slug] ? (
        <img src={LOGOS[slug]} alt="" loading="lazy" className="size-full rounded-2xl object-cover" />
      ) : (
        <span className="grid size-full place-items-center rounded-2xl bg-raised font-display text-lg font-black text-gold">{slug.slice(0, 3).toUpperCase()}</span>
      )}
    </span>
  );
}
