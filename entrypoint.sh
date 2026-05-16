#!/bin/sh
set -e

echo "==> Migrationlarni qo'llash..."
python manage.py migrate --noinput

echo "==> Static fayllarni yig'ish..."
python manage.py collectstatic --noinput --clear

echo "==> Superuser yaratish (agar mavjud bo'lmasa)..."
python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
username = '${DJANGO_SUPERUSER_USERNAME:-admin}'
password = '${DJANGO_SUPERUSER_PASSWORD:-admin1234}'
email    = '${DJANGO_SUPERUSER_EMAIL:-admin@omnibook.uz}'
if not User.objects.filter(username=username).exists():
    User.objects.create_superuser(username=username, email=email, password=password)
    print(f'Superuser yaratildi: {username}')
else:
    print(f'Superuser allaqachon mavjud: {username}')
"

echo "==> Server ishga tushmoqda..."
exec gunicorn omnibook.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 2 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile -
