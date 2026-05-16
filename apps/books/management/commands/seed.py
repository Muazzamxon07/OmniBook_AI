from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.books.models import Author, Genre, Publisher, Book
from apps.reviews.models import Review, Tag


SAMPLE = [
    {
        "title": "Oʻtkan kunlar",
        "author": "Abdulla Qodiriy",
        "year": 1925,
        "genre": "Klassika",
        "lang": "Oʻzbek",
        "pages": 416,
        "price": Decimal("85000"),
        "stock": 12,
        "description": (
            "Turkiston maʻrifatparvarlik davri muhabbat va fojea hikoyasi. "
            "Oʻzbek prozasining birinchi zamonaviy romani."
        ),
        "featured": True,
    },
    {
        "title": "Mehrobdan chayon",
        "author": "Abdulla Qodiriy",
        "year": 1929,
        "genre": "Klassika",
        "lang": "Oʻzbek",
        "pages": 384,
        "price": Decimal("78000"),
        "stock": 8,
        "description": "Xon saroyidagi ishq, hokimiyat va xiyonat haqidagi roman.",
    },
    {
        "title": "Sariq dev",
        "author": "Hamid Olimjon",
        "year": 1939,
        "genre": "Sheʻriyat",
        "lang": "Oʻzbek",
        "pages": 96,
        "price": Decimal("32000"),
        "stock": 25,
        "description": "Ertak va afsonalar ohangidagi xalqona dostonlar toʻplami.",
    },
    {
        "title": "Crime and Punishment",
        "author": "Fyodor Dostoyevsky",
        "year": 1866,
        "genre": "Falsafa",
        "lang": "Ingliz",
        "pages": 671,
        "price": Decimal("145000"),
        "stock": 6,
        "description": (
            "A young man’s descent into guilt, conscience and moral renewal. "
            "Sankt-Peterburg shahridagi falsafiy tergov."
        ),
        "featured": True,
    },
    {
        "title": "The Brothers Karamazov",
        "author": "Fyodor Dostoyevsky",
        "year": 1880,
        "genre": "Falsafa",
        "lang": "Ingliz",
        "pages": 824,
        "price": Decimal("165000"),
        "stock": 4,
        "description": "Iymon, shubha va otalik haqidagi sonʻggi buyuk roman.",
    },
    {
        "title": "Meditations",
        "author": "Marcus Aurelius",
        "year": 180,
        "genre": "Falsafa",
        "lang": "Ingliz",
        "pages": 256,
        "price": Decimal("69000"),
        "stock": 15,
        "description": "Stoik imperatorning shaxsiy daftari — fazilat va oʻlim.",
        "featured": True,
    },
    {
        "title": "Pride and Prejudice",
        "author": "Jane Austen",
        "year": 1813,
        "genre": "Romantik",
        "lang": "Ingliz",
        "pages": 432,
        "price": Decimal("88000"),
        "stock": 10,
        "description": "Ingliz qishloqlari, oqsuyak nikohlar va aql bilan yurakning tortishuvi.",
    },
    {
        "title": "Frankenstein",
        "author": "Mary Shelley",
        "year": 1818,
        "genre": "Gothik",
        "lang": "Ingliz",
        "pages": 280,
        "price": Decimal("75000"),
        "stock": 7,
        "description": "Ilm-fanning chegaralari va yaratilgan jonzotning yolgʻizligi.",
        "featured": True,
    },
    {
        "title": "Dune",
        "author": "Frank Herbert",
        "year": 1965,
        "genre": "Fantastika",
        "lang": "Ingliz",
        "pages": 688,
        "price": Decimal("135000"),
        "stock": 9,
        "description": "Choʻl sayyora, ziravor va siyosatning epik kosmik dostoni.",
    },
    {
        "title": "Sapiens",
        "author": "Yuval Noah Harari",
        "year": 2011,
        "genre": "Tarix",
        "lang": "Ingliz",
        "pages": 464,
        "price": Decimal("129000"),
        "stock": 14,
        "description": "Insoniyatning qisqa tarixi — gʻoyalar, mehnat va vahshat.",
    },
]

REVIEWS = [
    ("oʻtkan-kunlar", "4.5", "Tilning goʻzalligi — har bir jumla qadimiy oʻymakorlikdek. Yodga olinadi.", ["klassik", "muhabbat"]),
    ("crime-and-punishment", "5.0", "Inson ruhining qorongʻi yoʻlaklarini yoritadi. Falsafiy zarba.", ["falsafa", "iztirob"]),
    ("meditations", "4.5", "Har sahifada bir umrlik dars. Stoik daftaring boʻlsin.", ["falsafa", "stoiklik"]),
    ("frankenstein", "4.0", "Yolgʻizlikning eng yorqin metaforasi.", ["gothik", "yolgʻizlik"]),
    ("sapiens", "4.0", "Tarixga yangi optikadan qaraysan. Baʻzan ortiqcha umumlashtiradi.", ["tarix", "antropologiya"]),
]

EXTRA_USERS = [
    {
        "username": "bookworm99",
        "password": "pass1234",
        "reviews": [
            ("crime-and-punishment", "5.0"),
            ("the-brothers-karamazov", "4.5"),
            ("meditations", "5.0"),
            ("dune", "4.0"),
        ],
    },
    {
        "username": "readingclub",
        "password": "pass1234",
        "reviews": [
            ("sapiens", "4.5"),
            ("dune", "5.0"),
            ("frankenstein", "3.5"),
            ("pride-and-prejudice", "4.0"),
        ],
    },
    {
        "username": "philosophyfan",
        "password": "pass1234",
        "reviews": [
            ("meditations", "5.0"),
            ("crime-and-punishment", "4.5"),
            ("the-brothers-karamazov", "5.0"),
            ("sariq-dev", "3.0"),
        ],
    },
]


class Command(BaseCommand):
    help = "Seed sample books, authors, genres, and reviews."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        publisher, _ = Publisher.objects.get_or_create(name="Sharq Yulduzi", defaults={"city": "Toshkent"})

        for entry in SAMPLE:
            author, _ = Author.objects.get_or_create(name=entry["author"])
            genre, _ = Genre.objects.get_or_create(name=entry["genre"])
            book, created = Book.objects.get_or_create(
                title=entry["title"],
                defaults=dict(
                    description=entry["description"],
                    publication_year=entry["year"],
                    publisher=publisher,
                    language=entry["lang"],
                    pages=entry["pages"],
                    price=entry["price"],
                    stock=entry["stock"],
                    is_featured=entry.get("featured", False),
                ),
            )
            book.authors.add(author)
            book.genres.add(genre)
            self.stdout.write(self.style.SUCCESS(f"{'+' if created else '='} {book.title}"))

        demo, created = User.objects.get_or_create(
            username="omnireader",
            defaults={"email": "demo@example.com"},
        )
        if created:
            demo.set_password("omnipass")
            demo.save()

        for slug, rating, text, tag_names in REVIEWS:
            try:
                book = Book.objects.get(slug=slug)
            except Book.DoesNotExist:
                continue
            review, _ = Review.objects.update_or_create(
                book=book, user=demo,
                defaults={"rating": Decimal(rating), "text": text},
            )
            for tn in tag_names:
                tag, _ = Tag.objects.get_or_create(name=tn)
                review.tags.add(tag)
            self.stdout.write(self.style.SUCCESS(f"~ review: {book.title}"))

        for udata in EXTRA_USERS:
            user, created = User.objects.get_or_create(
                username=udata["username"],
                defaults={"email": f"{udata['username']}@example.com"},
            )
            if created:
                user.set_password(udata["password"])
                user.save()
            for slug, rating in udata["reviews"]:
                try:
                    book = Book.objects.get(slug=slug)
                except Book.DoesNotExist:
                    continue
                Review.objects.get_or_create(
                    book=book, user=user,
                    defaults={"rating": Decimal(rating), "text": ""},
                )
            self.stdout.write(self.style.SUCCESS(f"~ extra user: {udata['username']}"))

        self.stdout.write(self.style.SUCCESS("Seed complete."))
