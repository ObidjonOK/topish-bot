FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Tizim kutubxonalari (asyncpg uchun libpq kerak emas, lekin curl/healthcheck uchun foydali)
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Foydalanuvchini root emas qilamiz
RUN useradd -m -u 1000 bot && chown -R bot:bot /app
USER bot

CMD ["python", "bot.py"]
