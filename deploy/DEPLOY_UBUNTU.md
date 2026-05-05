# Ubuntu VPS ga to'liq deploy qilish (production)

Quyidagi qo'llanma toza Ubuntu 22.04 / 24.04 serverida ishlaydi. Bot `systemd`
service sifatida ishga tushiriladi va PostgreSQL bazasidan foydalanadi.

> Boshlashdan oldin: VPS ga `root` yoki `sudo` huquqi bilan SSH orqali ulanib oling.

---

## 1. Tizimni yangilash va kerakli paketlarni o'rnatish

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-venv python3-pip git postgresql postgresql-contrib build-essential libpq-dev ufw
```

## 2. Tizim foydalanuvchisini yaratish

Botni alohida foydalanuvchidan ishga tushirish — xavfsizlik talabi.

```bash
sudo useradd --system --create-home --shell /bin/bash dating
sudo mkdir -p /opt/dating-bot
sudo chown dating:dating /opt/dating-bot
```

## 3. PostgreSQL bazasini sozlash

```bash
sudo -u postgres psql <<'SQL'
CREATE USER dating WITH PASSWORD 'STRONG_PASSWORD_HERE';
CREATE DATABASE dating OWNER dating;
GRANT ALL PRIVILEGES ON DATABASE dating TO dating;
SQL
```

> `STRONG_PASSWORD_HERE` ni boshqasiga o'zgartiring va `.env` da bir xil yozing.

## 4. Kodni serverga ko'chirish

Agar Github repongiz bo'lsa:

```bash
sudo -u dating -H bash -lc '
  cd /opt/dating-bot
  git clone https://github.com/<USER>/<REPO>.git .
'
```

Yoki `scp` orqali:

```bash
scp -r ./dating-bot user@SERVER:/tmp/
sudo mv /tmp/dating-bot/* /opt/dating-bot/
sudo chown -R dating:dating /opt/dating-bot
```

## 5. Virtual muhit va kutubxonalar

```bash
sudo -u dating -H bash -lc '
  cd /opt/dating-bot
  python3 -m venv venv
  source venv/bin/activate
  pip install --upgrade pip
  pip install -r requirements.txt
'
```

## 6. `.env` faylini sozlash

```bash
sudo -u dating cp /opt/dating-bot/.env.example /opt/dating-bot/.env
sudo -u dating nano /opt/dating-bot/.env
```

Quyidagilarni to'ldiring:

```
BOT_TOKEN=8420...
ADMIN_IDS=860835923
DB_DSN=postgresql+asyncpg://dating:STRONG_PASSWORD_HERE@localhost:5432/dating
PAYMENT_PROVIDER_TOKEN=
PAYMENT_CURRENCY=XTR
DEFAULT_LANG=uz
LOG_LEVEL=INFO
```

> Telegram Stars (XTR) uchun `PAYMENT_PROVIDER_TOKEN` ni bo'sh qoldiring.
> Click/Payme/Stripe uchun BotFather-dan provider token oling va shu yerga yozing.

## 7. Migratsiyalarni qo'llash

```bash
sudo -u dating -H bash -lc '
  cd /opt/dating-bot
  source venv/bin/activate
  alembic upgrade head
'
```

## 8. systemd service ni ulash

```bash
sudo cp /opt/dating-bot/deploy/dating-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now dating-bot
sudo systemctl status dating-bot
```

Loglar:

```bash
sudo journalctl -u dating-bot -f
```

## 9. Yangilanishlarni chiqarish (rolling update)

```bash
sudo -u dating -H bash -lc '
  cd /opt/dating-bot
  git pull
  source venv/bin/activate
  pip install -r requirements.txt
  alembic upgrade head
'
sudo systemctl restart dating-bot
```

## 10. Firewall

Bot Telegram bilan tashqaridan polling qiladi — kiruvchi portlar talab qilinmaydi.
Webhook ishlatmoqchi bo'lsangiz 443/8443 ni oching:

```bash
sudo ufw allow OpenSSH
sudo ufw enable
```

## 11. Backup (sun'iy aql tavsiyasi)

```bash
# Kunlik PostgreSQL dump
sudo -u postgres bash -c '
  mkdir -p /var/backups/dating
  pg_dump dating | gzip > /var/backups/dating/$(date +%F).sql.gz
'
```

cron orqali har kuni 03:00 da:

```cron
0 3 * * * postgres pg_dump dating | gzip > /var/backups/dating/$(date +\%F).sql.gz
```

---

## Docker variantida ishga tushirish (alternativ)

Docker o'rnatilgan VPSda:

```bash
git clone https://github.com/<USER>/<REPO>.git /opt/dating-bot
cd /opt/dating-bot
cp .env.example .env
nano .env   # to'ldirib chiqing
docker compose up -d --build
docker compose logs -f bot
```

Migratsiya `migrate` xizmati orqali avtomatik qo'llaniladi.

---

## Tez-tez uchraydigan muammolar

- **`alembic.ini` topa olmadi** — har doim `cd /opt/dating-bot` dan boshlang.
- **`asyncpg.exceptions.InvalidPasswordError`** — DSN dagi parolda maxsus belgi bo'lsa, URL-encode qiling.
- **`Telegram says: 401 Unauthorized`** — `BOT_TOKEN` noto'g'ri yoki bot to'xtatilgan.
- **`Stars` to'lovi ishlamayapti** — `PAYMENT_CURRENCY=XTR` va `PAYMENT_PROVIDER_TOKEN=` bo'sh ekanini tekshiring.

## Click va Payme integratsiyasi (kelajak)

Telegram Stars ishlab turgani holda, mahalliy bozor uchun **Click**/**Payme**
provayderlarini qo'shish — `app/services/payments.py` da yangi funksiya
yaratish va `provider_token` ni BotFather → Payments orqali olish kifoya. Bot
infratuzilmasi tayyor.
