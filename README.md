# 💞 Dating bot — Telegram tanishuv boti (production-ready)

Bu @leomatchbot / Дайвинчик turidagi tanishuv boti. Modul tuzilishi, 3 til
qo'llab-quvvatlashi, PostgreSQL, Telegram Stars to'lovi, geolokatsiya filtri,
anti-spam middleware, Docker va systemd-bilan deploy qilinadigan to'liq paket.

## 🚀 Asosiy imkoniyatlar

- **3 til**: o'zbek, rus, ingliz — `/lang` orqali yoki anketadan o'zgartirish
- **Anketa**: ism, jins, yosh, kim qidiriladi, shahar, joylashuv, bio
- **Bir nechta media** — 1 dan 5 tagacha foto/video, media-album sifatida ko'rsatiladi
- **Aqlli qidiruv** — yosh oralig'i, kelgan like, geo-radius, boost-aktivlar oldinga
- **Mosliklar (matches)** — o'zaro like → bot orqali anonim chat
- **Premium**: cheksiz like, «kim seni like qildi», 24 soatlik boost
- **To'lov**: Telegram Stars (XTR) — provayder shart emas. Click/Payme uchun joy bor
- **Anti-spam**: per-user TTL throttle middleware
- **Modul tuzilishi**: aiogram 3 + SQLAlchemy 2 (async) + Alembic migratsiyalar
- **PostgreSQL** yoki SQLite (dev rejim) — DSN orqali tanlanadi
- **Deploy**: Docker / docker-compose va Ubuntu uchun `systemd` service

## 📁 Loyiha tuzilishi

```
dating-bot/
├── bot.py                          # Kirish nuqtasi
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── app/
│   ├── config.py                   # Pydantic settings
│   ├── states.py                   # FSM holatlari
│   ├── db/
│   │   ├── base.py                 # Async engine + session
│   │   ├── models.py               # SQLAlchemy 2.0 modellari
│   │   ├── repository.py           # CRUD funksiyalar
│   │   └── migrations/             # Alembic
│   ├── handlers/
│   │   ├── start.py
│   │   ├── language.py
│   │   ├── registration.py         # Anketa to'ldirish
│   │   ├── profile.py              # Ko'rish va tahrirlash
│   │   ├── browse.py               # Swipe / match / shikoyat
│   │   ├── chat.py                 # Anonim chat orqali bot
│   │   ├── premium.py              # Premium + to'lov
│   │   └── admin.py                # /ban /show /stats /grant
│   ├── keyboards/                  # Til-aware ReplyKeyboard / InlineKeyboard
│   ├── locales/                    # uz / ru / en
│   ├── middlewares/
│   │   ├── db.py                   # AsyncSession injection
│   │   ├── i18n.py                 # Foydalanuvchi tilini topish
│   │   └── throttle.py             # Anti-spam TTL
│   ├── services/
│   │   ├── matching.py             # Geo-radius bilan kandidat tanlash
│   │   └── payments.py             # Telegram Stars invoys yuborish
│   └── utils/
│       ├── geo.py                  # Haversine masofa
│       └── format.py               # Anketani matnga aylantirish
└── deploy/
    ├── dating-bot.service          # systemd unit
    └── DEPLOY_UBUNTU.md            # to'liq qo'llanma
```

## ⚡ Tezkor boshlash (lokal)

```bash
python -m venv venv
source venv/bin/activate              # Windowsda: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                  # token va admin_id ni to'ldiring
# SQLite — hech narsa qilmasdan ishlatish:
python bot.py
```

PostgreSQL bilan:

```bash
# .env ichida:
# DB_DSN=postgresql+asyncpg://dating:dating@localhost:5432/dating
alembic upgrade head
python bot.py
```

## 🐳 Docker bilan

```bash
cp .env.example .env
docker compose up -d --build
docker compose logs -f bot
```

## 🖥 Ubuntu VPS ga deploy

`deploy/DEPLOY_UBUNTU.md` — qadam-baqadam to'liq qo'llanma:
PostgreSQL sozlash, virtual muhit, Alembic migratsiyalari, systemd
unit faylini ulash, journalctl loglarini ko'rish, kunlik backup.

## 💎 Premium va to'lov

Bot Telegram Stars (XTR) bilan ishlaydi — provayder kerak emas.

- `PAYMENT_CURRENCY=XTR` va `PAYMENT_PROVIDER_TOKEN=` (bo'sh) qoldiring
- Foydalanuvchi `💎 Premium` ni bosadi → invoys → to'lov → premium faollashadi
- Click yoki Payme: BotFather → Payments → provider token olish → `.env` ga yozish

## 🛠 Admin komandalar

| Komanda                  | Vazifa                                          |
|--------------------------|-------------------------------------------------|
| `/stats`                 | Statistika: foydalanuvchilar, mosliklar, premium|
| `/complaints`            | Oxirgi 10 ta yopilmagan shikoyat                |
| `/show <tg_id>`          | Foydalanuvchi anketasi va statusi               |
| `/ban <tg_id>`           | Bloklash                                        |
| `/unban <tg_id>`         | Blokdan chiqarish                               |
| `/skip <complaint_id>`   | Shikoyatni yopish (ban qilmasdan)               |
| `/grant <tg_id> <days>`  | Qo'lda Premium berish                           |

## 🔐 Sozlamalar (`.env`)

| Kalit                      | Ma'no                                            |
|----------------------------|--------------------------------------------------|
| `BOT_TOKEN`                | BotFather-dan olingan token                      |
| `ADMIN_IDS`                | Vergul bilan ajratilgan tg_id ro'yxati           |
| `DB_DSN`                   | SQLAlchemy async DSN                             |
| `PAYMENT_PROVIDER_TOKEN`   | Click/Payme/Stripe token (XTR uchun bo'sh)       |
| `PAYMENT_CURRENCY`         | `XTR` yoki ISO valyuta kodi                      |
| `PREMIUM_PRICE_*`          | Tariflar narxi                                   |
| `RATE_LIMIT_PER_SEC`       | Bir foydalanuvchi uchun maks. tezlik             |
| `DEFAULT_LANG`             | `uz` / `ru` / `en`                               |
| `LOG_LEVEL`                | `INFO` / `DEBUG`                                 |

## 🧭 Yo'l xaritasi

- Click / Payme native integratsiyasi (REST API)
- Web admin panel (FastAPI + tablitsalar)
- AI orqali fotoni NSFW tekshiruv
- Webhook deploy (nginx + LE)
- Redis FSM storage (multi-instance)

---

Asl MVP versiyasi `bot.legacy.py` faylida saqlangan — etalon sifatida foydali.
