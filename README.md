---
title: TAJ DONATOR BOT
emoji: 💎
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
pinned: false
---

# TAJ DONATOR — website, API ва боти Telegram

## Деплои худкор ба Hugging Face Space аз GitHub Actions

Ин репозиторий бо GitHub Actions кодро месанҷад ва workflow-и
`.github/workflows/deploy-hf.yml` онро баъди push ба `main`
ба Space-и `Mahmadmurodov/ff-margedar-bot` мефиристад.

Барои фаъол кардани deploy як маротиба дар GitHub:
1. Settings → Secrets and variables → Actions → New repository secret.
2. Ном: `HF_TOKEN`.
3. Қимат: Hugging Face **Write** access token-и ҳисоби соҳиби Space.
4. Workflow-ро аз Actions → Validate and deploy TAJ DONATOR to Hugging Face Spaces → Run workflow иҷро кунед.

**Hardware-и Space:** `CPU Basic — Free` интихоб кунед. Ин барнома Docker ва CPU истифода мебарад;
`ZeroGPU` танҳо барои Gradio аст ва бо ин Docker Space мувофиқ нест.
`CPU Basic`-и ройгон метавонад Space-ро ҳангоми бекорӣ хобонад.

Токенро ба файл, код ё паём нанависед; танҳо GitHub Actions Secret истифода баред.

Ин Hugging Face Space сомонаи TAJ DONATOR, API-и версияи 1 ва ду боти Telegram-ро дар як сервер иҷро мекунад. Сомона аз ҷузвдони `web/` хизматрасонӣ мешавад; API, баланс, фармоишҳо ва ботҳо аз як пойгоҳи додаҳо истифода мебаранд.

## Чӣ тавр воқеан кор мекунад (муҳим)

Ягон бот "алмази ройгон тавлид" намекунад. Ин бот як **дилолӣ/reseller** аст:
шумо алмазро арзонтар мехаред (аз Garena/Codashop/UniPin/дилоли дигар) ва бо
нархи баландтар мефурӯшед — фарқият фоидаи шумост.

## ⚠️ Пойгоҳи додаҳо (Render-ро бе ин ҳаргиз накунед)

Агар `DATABASE_URL` холӣ бошад, бот ба як файли SQLite маҳаллӣ такя мекунад.
Дар Render-и **ройгон** диски доимӣ вуҷуд надорад — бинобар ин ҳар деплойи нав
контейнерро аз сифр месозад ва файли SQLite **тамоман тоза мешавад**: ҳамаи
корбарон, фармоишҳо, балансҳои реферал ва нархҳое, ки бо `/setprice`/
`/mapproduct`/`/addproduct` танзим кардаед — гум мешаванд.

Барои ҳалли доимӣ (ройгон): пойгоҳи додаҳоро ба [Supabase](https://supabase.com)
(Postgres-и ройгон) кӯчонед:

1. Дар supabase.com ҳисоб созед, лоиҳаи нав (`New project`) созед.
2. **Project Settings → Database → Connection string → URI**-ро кушоед.
   Курси "Session pooler" ё пайвасти мустақимро гиред (на "Transaction
   pooler" — ин бот раванди дарозмуддат аст, на serverless).
3. Дар аввали он сатр `postgresql://`-ро ба `postgresql+asyncpg://`
   иваз кунед.
4. Дар Render → Environment, тағйирёбандаи `DATABASE_URL`-ро бо ин сатр
   (бо парол) илова кунед, ва деплой кунед.

Пас аз ин, бот худкор ҳамаи ҷадвалҳоро дар Supabase месозад (ва маҳсулоти
пешфарзро мебанад), ва додаҳо дигар бо ҳеҷ деплой гум намешаванд.

## Чӣ ҳоло кор мекунад (out of the box)

- Феҳристи маҳсулот (бастаҳои алмаз) бо нарх ва арзиши харид (барои ҳисоби фоида)
- Ҷараёни пурраи фармоиш: интихоби баста → ID-и бозингар → тасдиқ
- Пардохт бо усули **"manual"**: мизоҷ бо карт мегузаронад, скриншот мефиристад,
  админ дар худи бот бо як тугма тасдиқ/рад мекунад
- Панели админ: `/addproduct`, `/products`, `/pending`, тугмаҳои тасдиқ/рад/"Delivered"
- Пас аз тасдиқи пардохт мизоҷ фавран огоҳ мешавад; пас аз "Delivered" низ

## Чӣ ҳанӯз кор намекунад ва бояд шумо пур кунед

Шумо гуфтед мехоҳед раванд **пурра худкор** бошад (ҳатто вақте офлайн ҳастед).
Барои ин ду интеграция бояд бо маълумоти воқеӣ пур карда шаванд — ман онҳоро
мадомест нагузоштам, зеро бе ҳисоби воқеӣ онҳо кор намекунанд ва хатари гирифтани
пул бе расонидани хизмат доранд:

1. **Пардохти онлайн (Alif/Paynet/Eskhata)** — `bot/services/payments.py`,
   синфи `AlifPayProvider`. Alif ҳуҷҷати оммавии API надорад — Shop ID, Secret
   Key ва имзои webhook-ро баъд аз бастани шартномаи мерчант аз Alif Business
   мегиред. Онҳоро пур карда, дар `.env` `PAYMENT_PROVIDER=alif` гузоред.
2. **Расонидани худкори алмаз/Stars** — ин ҳоло **сохта шудааст** барои
   [FazerCards](https://reseller.fazercards.com) (`bot/services/fazercards.py`
   + `bot/services/delivery.py`, синфи `FazerCardsDeliveryProvider`). Барои
   фаъол кардан:
   1. Дар Render `FAZERCARDS_API_KEY` ва `DELIVERY_PROVIDER=fazercards`
      гузоред.
   2. Дар бот (ҳамчун админ) `/fzr_categories Free Fire` занед — category_id-и
      дурустро ёбед.
   3. `/fzr_offers <category_id>` — рӯйхати offer_id-ҳоро бо нарх бинед.
   4. Барои ҳар маҳсулот: `/mapproduct <product_id> <category_id> <offer_id>`.
      Ин фармон худаш бонуси офери FazerCards-ро (масалан "110_diamonds" барои
      бастаи 100-адад = +10 бонус) муайян карда, дар маҳсулот сабт мекунад, то
      мизоҷ ҳамон бонусеро бинад, ки дар сайти таъминкунанда нишон дода мешавад.
      Агар нодуруст муайян шуд — бо дасти худ ислоҳ кунед: `/setbonus <product_id> <бонус>`.
   5. Ҳамин тавр — фармоиши он маҳсулот акнун худкор тавассути FazerCards
      иҷро мешавад (агар FazerCards field-и ID-и бозингарро худкор муайян
      карда натавонад, ба таври бехатар ба усули дастӣ бармегардад).
   6. `/fzr_validate_id` нишон медиҳад кадом category-ҳо санҷиши "номи
      аккаунт тавассути ID" (мисли Dilovar Bot) доранд — агар category-и
      шумо (масалан `free_fire_cis`) дар ин рӯйхат набошад, ин маҳдудияти
      худи FazerCards API аст, на хатои бот, ва барои он category ном
      нишон дода намешавад.

   Барои дилоли дигар (на FazerCards) — синфи умумии `AutoDeliveryProvider`-ро
   бо `deliver()`-и воқеии онҳо пур карда, `DELIVERY_PROVIDER=auto` гузоред.

То FazerCards-ро танзим накунед, бот дар усули **"manual"** кор мекунад:
пардохт бо расиди дастӣ тасдиқ мешавад, алмаз бо дасти админ фиристода шуда
бо як тугма қайд мешавад. Ин бехатар аст ва барои оғози тиҷорат кофӣ.

## Насб (санҷиши маҳаллӣ, дар компютери худ)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# .env-ро пур кунед: BOT_TOKEN аз @BotFather, ADMIN_CHAT_ID, ADMIN_USER_IDS
# PUBLIC_URL-ро холӣ гузоред — бот дар усули polling кор мекунад
python main.py
```

## Фаъол доштани бот 24 соат дар Render

Бот дар ду усул кор карда метавонад:

- **polling** (`PUBLIC_URL` холӣ) — барои санҷиши маҳаллӣ дар компютери худ.
- **webhook** (`PUBLIC_URL` пур) — барои Render ва дигар хостҳое, ки хидматро
  доим фаъол нигоҳ медоранд ва URL-и оммавӣ медиҳанд.

Қадамҳо дар Render (Web Service, на Background Worker, зеро webhook ба порт
гӯш мекунад):

1. Дар Render → Settings-и хидмати худ:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python main.py`
2. Дар Render → Environment, ин тағйирёбандаҳоро илова кунед:
   - `BOT_TOKEN` — токени бот аз @BotFather
   - `ADMIN_CHAT_ID` — ID-и гурӯҳи/чати админ (барои огоҳиномаҳо)
   - `ADMIN_USER_IDS` — ID-и телеграмии шумо (админ), бо вергул ҷудо
   - `PUBLIC_URL` — маҳз ҳамон URL-и хидмати шумо, масалан
     `https://diamond-bot-qakk.onrender.com` (бе `/` дар охир)
   - `TELEGRAM_WEBHOOK_SECRET` — як сатри тасодуфии дароз (масалан аз
     `openssl rand -hex 32`), барои амният
   - `PORT`-ро **насозед** — Render онро худаш медиҳад
3. Deploy кунед. Ҳангоми оғоз бот худаш ба Telegram мегӯяд "ба ин URL
   навсозиҳоро фиристед" (`set_webhook`).
4. Санҷиш: `https://diamond-bot-qakk.onrender.com/` бояд "OK" нишон диҳад.
   Баъд дар Telegram ба бот `/start` фиристед.

### Огоҳии муҳим — нигаҳдории маълумот

Дар нақшаи ройгони Render диски маҳаллӣ доим аст, аммо баъзан ҳангоми
редеплой/рестарт метавонад тоза шавад. Файли SQLite (`diamond_bot.db`) дар
он ҷо нигоҳ дошта мешавад — яъне фармоишу маҳсулоти шумо метавонанд гум
шаванд. Барои тиҷорати ҷиддӣ дар оянда беҳтараш ба базаи доимӣ (масалан
Render PostgreSQL, нақшаи пулакӣ) гузаред. Барои оғози кор ва санҷиш ин
кофист.

## Илова кардани маҳсулот

Дар боти Telegram (ҳамчун админ):

```
/addproduct Starter 100 10 8
/addstars Basic 100 15 12
```

(ном, миқдор — алмаз ё Stars, нархи фурӯш бо сомонӣ, нархи харид бо сомонӣ)

`/addproduct` бастаи алмази Free Fire месозад, `/addstars` бастаи Telegram
Stars. `/products` ҳарду навъро нишон медиҳад, `/delproduct <ID>` хомӯш
мекунад.

## Сохти лоиҳа

```
bot/
  config.py           # хониши .env
  states.py           # FSM-и ҷараёни фармоиш
  keyboards.py         # inline-тугмаҳо
  db/
    models.py          # User, Product, Order
    session.py         # SQLite engine/session
    repo.py             # CRUD
  services/
    payments.py        # PaymentProvider: manual (кор мекунад) + alif (скелет)
    delivery.py         # DeliveryProvider: manual (кор мекунад) + auto (скелет)
  handlers/
    customer.py        # /start, интихоби маҳсулот, фармоиш, пардохт
    admin.py             # /addproduct, /products, /pending, тасдиқ/рад/delivered
main.py                 # нуқтаи вуруд (polling)
```


## Рекламаи Raonson ва омори мағоза

- Ҳангоми кушодани меню, бот метавонад рекламаи дохиличатии Raonson-ро нишон диҳад — на бештар аз як маротиба дар 24 соат барои ҳар корбар.
- Тугмаи зеркашӣ ба [Raonson дар Google Play](https://play.google.com/store/apps/details?id=com.raonson.app) мебарад. Агар `PUBLIC_URL` танзим шуда бошад, клик тавассути `/promo/click` ҳисоб карда мешавад. Клик маънои насб кардани барномаро надорад.
- Рекламаи фармоишӣ: `/setad 24 https://example.com | Матни реклама` (1–168 соат).
- Хомӯш кардани ҳамаи паёмҳои реклама: `/stopad`.
- Омори реклама: `/campaignstats`.
- Омори фурӯш ва фармоишҳо: `/salesstats`.

**Маҳдудияти Telegram:** бот наметавонад баннери доимии «Реклама»-ро дар болои рӯйхати чатҳо, мисли Telegram Ads дар скриншот, ҷойгир кунад. Ин ҷойгиркунӣ аз системаи расмии Telegram Ads вобаста аст. Бот метавонад танҳо паёми рекламавиро дар дохили чати худ фиристад.


## Дастгирии танҳо тавассути Telegram

- Бот рақами телефон, WhatsApp ё Instagram-и дастгириро дар тугмаҳои тамос намоиш намедиҳад.
- Барои кушодани дастгирӣ аз фармони `/support` истифода баред.
- Дар Render тағйирёбандаи `SUPPORT_TELEGRAM_URL`-ро ба профили Telegram-и дастгирӣ гузоред, масалан `https://t.me/your_support_username`. То он даме, ки ин танзим нашавад, тугма ба канали мағоза меравад.
- `CONTACT_WHATSAPP_URL` ва `CONTACT_INSTAGRAM_URL` дигар истифода намешаванд.


## Customer wallet and API (MVP)

### Wallet
- Customers use `/wallet` to view their prepaid balance and create a top-up request for 50, 100, 200, or 500 TJS.
- Top-ups are **manual verification only**: the owner must independently confirm that the money actually arrived before using `/walletapprove <request_id> <payment_reference>`. `/walletpending` lists requests. Do not credit based only on a screenshot or an unverified claim.
- Wallet credit is recorded in a ledger with a unique request reference; the approval handler locks the request and rejects already-approved requests.
- This is not a payment-provider integration. A Telegram profile/QR link is not proof of payment. For automatic credit, connect a supported payment merchant API/webhook and verify its signed transaction status.

### Customer API
- Each customer can create/rotate a personal API secret with `/apikey`. The secret is shown once; only its SHA-256 hash is stored. Rotating it invalidates the previous key.
- Send the key as `Authorization: Bearer YOUR_API_KEY`.
- `GET /api/v1/me` — own Telegram ID and wallet balance.
- `GET /api/v1/products` — active product catalog and prices.
- `POST /api/v1/orders` — buy from the wallet. JSON: `{"product_id": 1, "recipient": "player-id-or-username"}`; requires a unique `Idempotency-Key` header. Same key + same payload returns the existing order and does not debit twice.
- `GET /api/v1/orders/{order_id}` — status of an order owned by that API-key user.
- API purchases debit the wallet and create the order/ledger/idempotency record in one DB transaction. Supplier fulfillment runs asynchronously; inspect order status and admin queue if it remains paid/processing.

Example:
```bash
curl -H "Authorization: Bearer YOUR_API_KEY" https://YOUR_RENDER_HOST/api/v1/me
curl -H "Authorization: Bearer YOUR_API_KEY" https://YOUR_RENDER_HOST/api/v1/products
curl -X POST https://YOUR_RENDER_HOST/api/v1/orders \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Idempotency-Key: site-order-00001" \
  -H "Content-Type: application/json" \
  -d '{"product_id":1,"recipient":"123456789"}'
```

Treat API keys as passwords. Do not embed a server-side key in public browser JavaScript or a mobile app. Give each site/bot its own customer's key and keep it in server-side environment secrets. The API currently has no automated payment gateway, per-key rate limiting, or full refund endpoint; test with small values/staging before live sales.


## Дизайни ҷолиб ва аниматсияи истиқбол

- Бот аниматсияи истиқболро аз `WELCOME_ANIMATION_FILE_ID` мефиристад.
- Барои гирифтани `file_id`, аз аккаунти админ ба бот видеои MP4/GIF фиристед.
  Бот `file_id`-ро бармегардонад; онро дар Environment-и хостинг ҳамчун
  `WELCOME_ANIMATION_FILE_ID` гузоред. Файли видео ё токенҳоро ба Git commit накунед.
- Барои таҷрибаи фарқкунанда аз ботҳои дигар, менюи мавҷудаи TAJ DONATOR,
  матнҳои тоҷикӣ, нишонаҳои 💎/🎁 ва ҷараёни фармоиши худро нигоҳ доред.
  Ҳаракатҳои видео барои сохтани аниматсияи истиқбол ҳамчун илҳоми умумӣ истифода
  мешаванд; тарҳи рақиб айнан нусхабардорӣ намешавад.

## Uptime ва хостинг

`KEEPALIVE_PING_SECONDS` бо нобаёнӣ `0` аст. Self-ping танҳо метавонад
фаъол будани хидматро санҷад, аммо кафолати бедор мондан намедиҳад ва
маҳдудияти нақшаи ройгони провайдерро аз байн намебарад. Барои uptime-и воқеии
24/7 нақшаи always-on-и пулакӣ ё VPS истифода кунед. Танзимоти хостингро
дар панели провайдер иҷро кунед; токенҳо ва `DATABASE_URL` танҳо дар
Environment Secrets нигоҳ дошта шаванд.
