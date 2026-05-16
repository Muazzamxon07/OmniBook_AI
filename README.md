# OmniBook AI

Online kitob doʻkoni + Letterboxd uslubidagi ijtimoiy platforma + AI kurator.
Universitet kurs ishi sifatida Django'da yozilmoqda.

## Tez ishga tushirish

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env

python manage.py migrate
python manage.py seed
python manage.py embed_books      # AI semantik indeks (~120 MB model yuklanadi)
python manage.py analyze_reviews  # mavjud sharhlar uchun sentiment + tag
python manage.py createsuperuser  # ixtiyoriy
python manage.py runserver
```

Demo foydalanuvchi: `omnireader` / `omnipass`.

## Funksiyalar

- **Kutubxona** (`/books/`) — kitob katalogi, qidirish, janr filtri
- **Sharhlar** (Letterboxd uslubi) — 0.5-5 baho, sentiment + auto-tag
- **AI Kurator** (`/curator/`) — tabiiy tilda istakni yozing, semantic search natija qaytaradi
- **Savat** (`/cart/`) — kitoblarni qoʻshish, miqdorni tahrirlash, oʻchirish
- **Buyurtma** (`/orders/`) — yetkazib berish maʼlumotlari, buyurtma tarixi
- **Admin panel** (`/admin/`) — barcha resurslar boshqaruvi

## Stack

- Django 5.1 + SQLite
- Django Templates + HTMX
- `sentence-transformers` (embeddings, multilingual)
- `keybert` (avtomatik tag chiqarish)
- Lexicon-based sentiment (offline, instant)

## Dizayn

19-asr ohangidagi sepia palitra (`#f4ecd8` qogʻoz, `#7a1f1f` sharob),
EB Garamond + Playfair Display shriftlari, ornament chiziqlar.
