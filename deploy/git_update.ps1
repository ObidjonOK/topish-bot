# Topish bot — Git orqali yangilanish chiqarish.
# Foydalanish: D:\dating-bot da PowerShell ochib:
#     .\deploy\git_update.ps1 "izohingiz bu yerda"
#
# Birinchi marta GitHub sozlangan bo'lishi kerak.

param(
    [Parameter(Mandatory=$true)]
    [string]$message
)

$SERVER_IP = "46.225.88.131"
$SERVER_USER = "root"

# 1) Lokal commit + push
Write-Host "==> O'zgartirishlarni Git ga saqlash..." -ForegroundColor Cyan
git add .
git commit -m $message
git push

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Git push xato berdi. Internetni va GitHub login ni tekshiring." -ForegroundColor Red
    exit 1
}

# 2) Serverda pull + restart
Write-Host "==> Serverda yangilashni qo'llash..." -ForegroundColor Cyan
ssh "${SERVER_USER}@${SERVER_IP}" @"
cd /opt/dating-bot
git pull
sudo -u dating bash -c 'source venv/bin/activate && pip install -q -r requirements.txt && alembic upgrade head'
systemctl restart dating-bot
sleep 2
systemctl is-active dating-bot && echo '✅ Bot yangilandi.' || echo '❌ Bot xato beryapti.'
"@

Write-Host ""
Write-Host "==> Tayyor! 🎉" -ForegroundColor Green
