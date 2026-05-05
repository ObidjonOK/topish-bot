#!/usr/bin/env bash
# Topish bot — serverda GitHub'dan yangilanishni olish va botni qayta ishga tushirish.
# Foydalanish: bash /opt/dating-bot/deploy/server_update.sh
set -e

cd /opt/dating-bot

echo "==> Git'dan yangilanish..."
sudo -u dating git pull

echo "==> Kutubxonalar..."
sudo -u dating bash -c "source venv/bin/activate && pip install -q -r requirements.txt"

echo "==> Migratsiyalar..."
sudo -u dating bash -c "source venv/bin/activate && alembic upgrade head" 2>/dev/null || true

echo "==> Botni qayta yoqish..."
systemctl restart dating-bot

sleep 2
if systemctl is-active --quiet dating-bot; then
    echo "✅ Bot yangilandi va ishlamoqda."
else
    echo "❌ Bot xato beryapti. Loglar:"
    journalctl -u dating-bot -n 20 --no-pager
fi
