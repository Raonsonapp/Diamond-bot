const LOGOS: Record<string, string> = {
  freefire: "https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Free_Fire.png",
  ffid: "https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Free_Fire.png",
  pubg: "https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Pubg_Mobile.png",
  mlbb: "https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Mobile_Legends.png",
  telegram: "https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Telegram_Stars.png",
  standoff: "https://raw.githubusercontent.com/Raonsonapp/Diamond-bot/main/assets/Logo/Stand_off.png",
};

export function GameMark({ slug, size = "md" }: { slug: string; size?: "sm" | "md" | "lg" }) {
  const box = size === "lg" ? "size-[4.5rem]" : size === "sm" ? "size-14" : "size-16";
  return (
    <span className={`glass-mark grid shrink-0 place-items-center overflow-hidden ${box}`} aria-hidden="true">
      {LOGOS[slug] ? (
        <img src={LOGOS[slug]} alt="" loading="lazy" className="size-full object-contain p-1.5" />
      ) : (
        <span className="font-display text-lg font-black text-gold">{slug.slice(0, 3).toUpperCase()}</span>
      )}
    </span>
  );
}
