# OmniBook AI — Dockerfile (CPU-optimized)
FROM python:3.12-slim

# Minimal system deps — faqat Pillow uchun kerak
RUN apt-get update && apt-get install -y --no-install-recommends \
    libjpeg-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 1) torch CPU-only — avval o'rnatiladi (CUDA versiyasi yuklanmasligi uchun)
RUN pip install --no-cache-dir \
    torch --index-url https://download.pytorch.org/whl/cpu

# 2) Qolgan paketlar
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Project fayllarini ko'chirish
COPY . .

# entrypoint
RUN chmod +x entrypoint.sh

# Static va media papkalar + build-time collectstatic
RUN mkdir -p staticfiles media
ENV DJANGO_SECRET_KEY=build-time-dummy
RUN python manage.py collectstatic --noinput --clear
ENV DJANGO_SECRET_KEY=

EXPOSE 8000

ENTRYPOINT ["sh", "entrypoint.sh"]
