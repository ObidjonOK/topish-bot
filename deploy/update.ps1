# Topish bot — yangilanishni serverga jo'natadi va xizmatni qayta yoqadi.
# Foydalanish: D:\dating-bot da PowerShell ochib:
#     .\deploy\update.ps1
#
# 1-marta ishlatishdan oldin SERVER_IP ni o'z IP'ingizga o'zgartiring (pastda).

$SERVER_IP = "46.225.88.131"
$SERVER_USER = "root"
$LOCAL_DIR = "D:\dating-bot"
$REMOTE_DIR = "/opt/dating-bot"

Write-Host "==> Kodni serverga yuborish ($SERVER_IP)..." -ForegroundColor Cyan

# Faqat kerakli papkalarni yuboramiz, .env va dating.db ga tegmaymiz
scp -r "$LOCAL_DIR\app" "$LOCAL_DIR\bot.py" "$LOCAL_DIR\requirements.txt" `
    "$LOCAL_DIR\alembic.ini" "$LOCAL_DIR\deploy" "$LOCAL_DIR\brand" `
    "${SERVER_USER}@${SERVER_IP}:${REMOTE_DIR}/"

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Fayl yuborishda xato. Internet va parolni tekshiring." -ForegroundColor Red
    exit 1
}

Write-Host "==> Migratsiya va botni qayta yoqish..." -ForegroundColor Cyan

# Server tomonida: kutubxonalarni yangilash, migratsiya, restart
ssh "${SERVER_USER}@${SERVER_IP}" @"
cd $REMOTE_DIR
chown -R dating:dating .
sudo -u dating bash -c 'source venv/bin/activate && pip install -q -r requirements.txt && alembic upgrade head'
systemctl restart dating-bot
sleep 2
systemctl is-active dating-bot && echo '✅ Bot qayta ishga tushdi.' || echo '❌ Bot xato beryapti — journalctl -u dating-bot -n 30'
"@

Write-Host ""
Write-Host "==> Tayyor!" -ForegroundColor Green
Write-Host "Loglarni ko'rish uchun:" -ForegroundColor Yellow
Write-Host "    ssh $SERVER_USER@$SERVER_IP 'journalctl -u dating-bot -f'"
