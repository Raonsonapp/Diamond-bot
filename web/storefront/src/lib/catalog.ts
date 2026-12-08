export type Category = "battle" | "moba" | "social" | "strategy" | "pc";

export type Pack = {
  id: string;
  amount: number;
  unit: string;
  price: number;
  tag?: "best" | "popular";
  kind?: "gem" | "voucher" | "pass" | "level";
};

export type Game = {
  slug: string;
  name: string;
  category: Category;
  currencyTg: string;
  currencyRu: string;
  needsZone: boolean;
  needsLogin: boolean;
  servers?: string[];
  blurbTg: string;
  blurbRu: string;
  howTg: string;
  howRu: string;
  packs: Pack[];
};

export const GAMES: Game[] = [
  {
    slug: "freefire",
    name: "Free Fire",
    category: "battle",
    currencyTg: "алмос",
    currencyRu: "алмазов",
    needsZone: false,
    needsLogin: false,
    blurbTg: "Алмос ба ҳисоби Free Fire танҳо бо ID-и бозигар.",
    blurbRu: "Алмазы на аккаунт Free Fire — только по ID игрока.",
    howTg: "Профилро кушоед. ID дар зери никнейм аст — рақамро бе фосила нусхабардорӣ кунед.",
    howRu: "Откройте профиль. ID под ником — скопируйте число без пробелов.",
    packs: [
      { id: "ff-110", amount: 110, unit: "алм", price: 9 },
      { id: "ff-341", amount: 341, unit: "алм", price: 26, tag: "popular" },
      { id: "ff-572", amount: 572, unit: "алм", price: 41 },
      { id: "ff-1166", amount: 1166, unit: "алм", price: 81, tag: "popular" },
      { id: "ff-2398", amount: 2398, unit: "алм", price: 160 },
      { id: "ff-6160", amount: 6160, unit: "алм", price: 400, tag: "best" },
      { id: "ff-week", amount: 1, unit: "ҳафта", price: 18, kind: "voucher" },
      { id: "ff-month", amount: 1, unit: "моҳ", price: 55, kind: "pass" },
      { id: "ff-l6", amount: 6, unit: "Level", price: 5.5, kind: "level" },
      { id: "ff-l10", amount: 10, unit: "Level", price: 6, kind: "level" },
      { id: "ff-l15", amount: 15, unit: "Level", price: 7, kind: "level" },
      { id: "ff-l20", amount: 20, unit: "Level", price: 8, kind: "level" },
      { id: "ff-l25", amount: 25, unit: "Level", price: 8, kind: "level" },
      { id: "ff-l30", amount: 30, unit: "Level", price: 9, kind: "level" },
    ],
  },
  {
    slug: "ffid",
    name: "FF Индонезия",
    category: "battle",
    currencyTg: "алмос",
    currencyRu: "алмазов",
    needsZone: false,
    needsLogin: false,
    blurbTg: "Алмоси Free Fire Индонезия танҳо бо ID.",
    blurbRu: "Алмазы Free Fire Indonesia только по ID.",
    howTg: "ID-и бозигарро аз профил гиред. Парол лозим нест.",
    howRu: "Возьмите ID из профиля. Пароль не нужен.",
    packs: [
      { id: "id-50", amount: 50, unit: "алм", price: 8 },
      { id: "id-100", amount: 100, unit: "алм", price: 12, tag: "popular" },
    ],
  },
  {
    slug: "pubg",
    name: "PUBG Mobile",
    category: "battle",
    currencyTg: "UC",
    currencyRu: "UC",
    needsZone: false,
    needsLogin: false,
    blurbTg: "UC, Prime ва Royale Pass — бо Character ID, бе парол.",
    blurbRu: "UC на аккаунт PUBG Mobile по Character ID, без пароля.",
    howTg: "Дар профил Character ID-ро ёбед (рақами дароз). Онро пурра ворид кунед.",
    howRu: "В профиле найдите Character ID и введите его целиком.",
    packs: [
      { id: "pg-60", amount: 60, unit: "UC", price: 13 },
      { id: "pg-325", amount: 325, unit: "UC", price: 58, tag: "popular" },
      { id: "pg-660", amount: 660, unit: "UC", price: 110 },
      { id: "pg-1800", amount: 1800, unit: "UC", price: 280, tag: "best" },
      { id: "pg-3850", amount: 3850, unit: "UC", price: 560 },
      { id: "pg-pass", amount: 1, unit: "Pass", price: 95, kind: "pass" },
    ],
  },
  {
    slug: "mlbb",
    name: "Mobile Legends",
    category: "moba",
    currencyTg: "алмос",
    currencyRu: "алмазов",
    needsZone: true,
    needsLogin: false,
    blurbTg: "Алмос бо ID ва Zone ID. Пеш аз пардохт никнеймро санҷед.",
    blurbRu: "Алмазы по ID и Zone ID. Перед оплатой сверьте ник.",
    howTg: "Дар гӯшаи чапи боло ID ва (Zone ID) дар қавс нишон дода мешавад.",
    howRu: "В левом верхнем углу: ID и Zone ID в скобках.",
    packs: [
      { id: "ml-86", amount: 86, unit: "алм", price: 16 },
      { id: "ml-172", amount: 172, unit: "алм", price: 30 },
      { id: "ml-257", amount: 257, unit: "алм", price: 42, tag: "popular" },
      { id: "ml-706", amount: 706, unit: "алм", price: 105, tag: "best" },
      { id: "ml-2195", amount: 2195, unit: "алм", price: 310 },
    ],
  },
  {
    slug: "telegram",
    name: "Telegram Stars",
    category: "social",
    currencyTg: "Stars",
    currencyRu: "Stars",
    needsZone: false,
    needsLogin: false,
    blurbTg: "Stars барои тӯҳфа ва Premium-функсияҳо. ID-и рақамии Telegram.",
    blurbRu: "Stars для подарков и функций Premium. Числовой ID Telegram.",
    howTg: "Дар Telegram: Танзимот → мукаммал → ID-и рақамиро гиред, ё @userinfobot.",
    howRu: "Telegram: Настройки → Дополнительно, либо бот @userinfobot.",
    packs: [
      { id: "tg-50", amount: 50, unit: "Stars", price: 11 },
      { id: "tg-100", amount: 100, unit: "Stars", price: 20, tag: "popular" },
      { id: "tg-250", amount: 250, unit: "Stars", price: 46 },
      { id: "tg-500", amount: 500, unit: "Stars", price: 88, tag: "best" },
      { id: "tg-1000", amount: 1000, unit: "Stars", price: 168 },
    ],
  },
  {
    slug: "standoff",
    name: "Standoff 2",
    category: "battle",
    currencyTg: "Gold",
    currencyRu: "Gold",
    needsZone: false,
    needsLogin: false,
    blurbTg: "Тиллои Standoff 2 бо ID-и бозӣ.",
    blurbRu: "Золото Standoff 2 по игровому ID.",
    howTg: "Профил → ID дар зери ном. Рақамро бе ҳарфҳои иловагӣ гузоред.",
    howRu: "Профиль → ID под именем. Только цифры.",
    packs: [
      { id: "so-100", amount: 100, unit: "G", price: 8 },
      { id: "so-500", amount: 500, unit: "G", price: 32, tag: "popular" },
      { id: "so-1000", amount: 1000, unit: "G", price: 58, tag: "best" },
      { id: "so-3000", amount: 3000, unit: "G", price: 160 },
    ],
  },
  {
    slug: "brawl",
    name: "Brawl Stars",
    category: "strategy",
    currencyTg: "гем",
    currencyRu: "гемов",
    needsZone: false,
    needsLogin: false,
    blurbTg: "Гемҳо бо теги бозигар (масалан #2PP).",
    blurbRu: "Гемы по тегу игрока (например #2PP).",
    howTg: "Профил → тегро нусхабардорӣ кунед. Аломати # ҳатмӣ нест.",
    howRu: "Профиль → скопируйте тег. Символ # можно не писать.",
    packs: [
      { id: "br-30", amount: 30, unit: "гем", price: 12 },
      { id: "br-80", amount: 80, unit: "гем", price: 28, tag: "popular" },
      { id: "br-170", amount: 170, unit: "гем", price: 55, tag: "best" },
      { id: "br-360", amount: 360, unit: "гем", price: 105 },
    ],
  },
  {
    slug: "coc",
    name: "Clash of Clans",
    category: "strategy",
    currencyTg: "гем",
    currencyRu: "гемов",
    needsZone: false,
    needsLogin: false,
    blurbTg: "Гем барои Clash of Clans бо теги деҳа.",
    blurbRu: "Гемы Clash of Clans по тегу деревни.",
    howTg: "Профил → теги бозигар. Онро ворид кунед.",
    howRu: "Профиль → тег игрока. Вставьте его в поле.",
    packs: [
      { id: "coc-80", amount: 80, unit: "гем", price: 14 },
      { id: "coc-500", amount: 500, unit: "гем", price: 55, tag: "popular" },
      { id: "coc-1200", amount: 1200, unit: "гем", price: 120, tag: "best" },
      { id: "coc-2500", amount: 2500, unit: "гем", price: 240 },
    ],
  },
  {
    slug: "codm",
    name: "Call of Duty Mobile",
    category: "battle",
    currencyTg: "CP",
    currencyRu: "CP",
    needsZone: false,
    needsLogin: false,
    blurbTg: "CP (COD Points) бо UID-и бозигар.",
    blurbRu: "CP по UID игрока Call of Duty Mobile.",
    howTg: "Профил → UID. Рақамро пурра, бе фосила гузоред.",
    howRu: "Профиль → UID. Введите число целиком.",
    packs: [
      { id: "cd-80", amount: 80, unit: "CP", price: 12 },
      { id: "cd-420", amount: 420, unit: "CP", price: 48, tag: "popular" },
      { id: "cd-880", amount: 880, unit: "CP", price: 95, tag: "best" },
      { id: "cd-2400", amount: 2400, unit: "CP", price: 240 },
    ],
  },
  {
    slug: "steam",
    name: "Steam",
    category: "pc",
    currencyTg: "USD",
    currencyRu: "USD",
    needsZone: false,
    needsLogin: true,
    blurbTg: "Пуркунии ҳамёни Steam бо логин. Парол ҳеҷ гоҳ пурсида намешавад.",
    blurbRu: "Пополнение кошелька Steam по логину. Пароль не нужен и не запрашивается.",
    howTg: "Логини Steam-ро нависед (на почта). Минтақаи ҳисоб бояд бо доллар мувофиқ бошад.",
    howRu: "Укажите логин Steam, не почту. Регион кошелька должен принимать доллары.",
    packs: [
      { id: "st-5", amount: 5, unit: "USD", price: 58 },
      { id: "st-10", amount: 10, unit: "USD", price: 112, tag: "popular" },
      { id: "st-20", amount: 20, unit: "USD", price: 218, tag: "best" },
      { id: "st-50", amount: 50, unit: "USD", price: 530 },
    ],
  },
  {
    slug: "genshin",
    name: "Genshin Impact",
    category: "pc",
    currencyTg: "кристалл",
    currencyRu: "кристаллов",
    needsZone: false,
    needsLogin: false,
    servers: ["America", "Europe", "Asia", "TW/HK/MO"],
    blurbTg: "Кристаллҳои генезис бо UID ва сервер.",
    blurbRu: "Кристаллы генезиса по UID и серверу.",
    howTg: "Менюи Paimon → UID дар гӯшаи поён. Серверро дақиқ интихоб кунед.",
    howRu: "Меню Паймон → UID внизу экрана. Выберите верный сервер.",
    packs: [
      { id: "gi-60", amount: 60, unit: "крист", price: 14 },
      { id: "gi-300", amount: 300, unit: "крист", price: 62, tag: "popular" },
      { id: "gi-980", amount: 980, unit: "крист", price: 185, tag: "best" },
      { id: "gi-1980", amount: 1980, unit: "крист", price: 360 },
    ],
  },
];

export const CATEGORIES: Category[] = ["battle", "moba", "strategy", "social", "pc"];

export function getGame(slug: string): Game | undefined {
  return GAMES.find((game) => game.slug === slug);
}

export function fromPrice(game: Game): number {
  return Math.min(...game.packs.map((pack) => pack.price));
}

const NAMES = ["Шерзод", "Фарҳод", "Малика", "Азиз", "Нигина", "Ҷамшед", "Парвиз", "Мадина", "Сомон", "Дилноза"];

export function nicknameFromId(id: string): string {
  let hash = 0;
  for (const char of id.trim().toLowerCase()) {
    hash = (hash * 33 + char.charCodeAt(0)) >>> 0;
  }
  return `${NAMES[hash % NAMES.length]}${(hash % 80) + 12}`;
}

export function gameBlurb(game: Game, lang: string): string {
  if (lang === "tg") return game.blurbTg;
  if (lang === "en") return BLURB_EN[game.slug] ?? game.blurbRu;
  if (lang === "uz") return BLURB_UZ[game.slug] ?? game.blurbRu;
  return game.blurbRu;
}

export function gameHow(game: Game, lang: string): string {
  if (lang === "tg") return game.howTg;
  if (lang === "en") return HOW_EN[game.slug] ?? game.howRu;
  if (lang === "uz") return HOW_UZ[game.slug] ?? game.howRu;
  return game.howRu;
}

const BLURB_EN: Record<string, string> = {
  freefire: "Free Fire diamonds by player ID only.",
  pubg: "UC for PUBG Mobile by Character ID, no password.",
  mlbb: "Diamonds with ID and Zone ID. Check the nickname first.",
  telegram: "Telegram Stars by numeric Telegram ID.",
  standoff: "Standoff 2 gold by game ID.",
  brawl: "Gems by player tag.",
  coc: "Clash of Clans gems by village tag.",
  codm: "COD Points by player UID.",
  steam: "Steam wallet by login. Password is never asked.",
  genshin: "Genesis crystals by UID and server.",
};

const BLURB_UZ: Record<string, string> = {
  freefire: "Free Fire olmoslari faqat o'yinchi ID si bilan.",
  pubg: "PUBG Mobile UC, Character ID bilan, parolsiz.",
  mlbb: "Olmos ID va Zone ID bilan. Avval nikni tekshiring.",
  telegram: "Telegram Stars raqamli ID bilan.",
  standoff: "Standoff 2 oltini o'yin ID si bilan.",
  brawl: "Gemlar o'yinchi tegi bilan.",
  coc: "Clash of Clans gemlari qishloq tegi bilan.",
  codm: "CP o'yinchi UID si bilan.",
  steam: "Steam hamyoni login bilan. Parol so'ralmaydi.",
  genshin: "Genesis kristallari UID va server bilan.",
};

const HOW_EN: Record<string, string> = {
  freefire: "Open your profile. The ID is under the nickname — copy the digits.",
  pubg: "In the profile, copy the full Character ID.",
  mlbb: "Top left shows the ID and the Zone ID in brackets.",
  telegram: "Telegram settings, or the numeric ID from a user-info bot.",
  standoff: "Profile, ID under the name. Digits only.",
  brawl: "Profile, copy the tag. The # is optional.",
  coc: "Profile, player tag.",
  codm: "Profile, UID, digits only.",
  steam: "Enter the Steam login, not the email.",
  genshin: "Menu, UID at the bottom. Pick the right server.",
};

const HOW_UZ: Record<string, string> = {
  freefire: "Profilni oching. ID nik ostida — raqamni nusxa oling.",
  pubg: "Profilda Character ID ni to'liq kiriting.",
  mlbb: "Chap yuqorida ID va qavs ichida Zone ID.",
  telegram: "Telegram sozlamalari yoki raqamli ID.",
  standoff: "Profil, ism ostidagi ID. Faqat raqam.",
  brawl: "Profil, tegni nusxa oling. # shart emas.",
  coc: "Profil, o'yinchi tegi.",
  codm: "Profil, UID, faqat raqam.",
  steam: "Steam loginini yozing, pochtani emas.",
  genshin: "Menyu, pastdagi UID. To'g'ri serverni tanlang.",
};
