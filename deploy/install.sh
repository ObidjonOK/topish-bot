#!/usr/bin/env bash
# Topish bot — Ubuntu serverda bir martalik o'rnatish skripti.
# Foydalanish:
#   sudo bash /opt/dating-bot/deploy/install.sh
# Skript tugagandan keyin:
#   sudo nano /opt/dating-bot/.env   # token, admin_id, parol kiriting
#   sudo systemctl restart dating-bot
set -euo pipefail

APP_DIR="/opt/dating-bot"
APP_USER="dating"
DB_NAME="dating"
DB_USER="dating"
DB_PASS="$(openssl rand -hex 16)"

echo "==> 1/7 Tizim paketlarini yangilash..."
apt update -y
apt install -y python3 python3-venv python3-pip postgresql postgresql-contrib build-essential libpq-dev ufw

echo "==> 2/7 Foydalanuvchi yaratish..."
if ! id -u "$APP_USER" >/dev/null 2>&1; then
    useradd --system --create-home --shell /bin/bash "$APP_USER"
fi
mkdir -p "$APP_DIR"
chown -R "$APP_USER:$APP_USER" "$APP_DIR"

echo "==> 3/7 PostgreSQL bazasini yaratish..."
sudo -u postgres psql <<SQL || true
DROP DATABASE IF EXISTS $DB_NAME;
DROP USER IF EXISTS $DB_USER;
CREATE USER $DB_USER WITH PASSWORD '$DB_PASS';
CREATE DATABASE $DB_NAME OWNER $DB_USER;
GRANT ALL PRIVILEGES ON DATABASE $DB_NAME TO $DB_USER;
SQL

echo "==> 4/7 Virtual muhit va kutubxonalar..."
sudo -u "$APP_USER" -H bash -lc "
    cd $APP_DIR
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
"

echo "==> 5/7 .env faylini yaratish..."
if [ ! -f "$APP_DIR/.env" ]; then
    cp "$APP_DIR/.env.example" "$APP_DIR/.env"
fi
# DSN ni avtomatik to'ldirish
sed -i "s|^DB_DSN=.*|DB_DSN=postgresql+asyncpg://$DB_USER:$DB_PASS@localhost:5432/$DB_NAME|" "$APP_DIR/.env"
chown "$APP_USER:$APP_USER" "$APP_DIR/.env"
chmod 600 "$APP_DIR/.env"

echo "==> 6/7 Migratsiyalar..."
sudo -u "$APP_USER" -H bash -lc "
    cd $APP_DIR
    source venv/bin/activate
    alembic upgrade head
"

echo "==> 7/7 systemd xizmatini ulash..."
cp "$APP_DIR/deploy/dating-bot.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable dating-bot

ufw --force enable
ufw allow OpenSSH

echo
echo "✅ TAYYOR! Endi quyidagini bajaring:"
echo
echo "   1) .env faylini ochib BOT_TOKEN va ADMIN_IDS ni to'ldiring:"
echo "        sudo nano $APP_DIR/.env"
echo
echo "   2) Botni ishga tushiring:"
echo "        sudo systemctl start dating-bot"
echo
echo "   3) Loglarni ko'rish:"
echo "        sudo journalctl -u dating-bot -f"
echo
echo "PostgreSQL paroli (kerak bo'lsa eslab qoling): $DB_PASS"
