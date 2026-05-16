from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils.text import slugify

from apps.books.models import Book


class Tag(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True, blank=True)
    auto_extracted = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:70]
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Review(models.Model):
    class Sentiment(models.TextChoices):
        POSITIVE = "positive", "Ijobiy"
        NEUTRAL = "neutral", "Bitaraf"
        NEGATIVE = "negative", "Salbiy"

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews"
    )
    rating = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        validators=[MinValueValidator(Decimal("0.5")), MaxValueValidator(Decimal("5.0"))],
    )
    text = models.TextField(blank=True)
    contains_spoiler = models.BooleanField(default=False)
    tags = models.ManyToManyField(Tag, related_name="reviews", blank=True)
    sentiment = models.CharField(
        max_length=10, choices=Sentiment.choices, blank=True
    )
    sentiment_score = models.FloatField(blank=True, null=True)
    philosophical_insight = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["book", "user"], name="unique_user_review_per_book"
            )
        ]

    def __str__(self) -> str:
        return f"{self.user} → {self.book} ({self.rating})"


class BookList(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="booklists"
    )
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, blank=True)
    description = models.TextField(blank=True)
    is_public = models.BooleanField(default=True)
    books = models.ManyToManyField(Book, through="BookListItem", related_name="in_lists")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "slug"], name="unique_list_slug_per_user"
            )
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:140] or "roʻyxat"
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.user}: {self.name}"


class BookListItem(models.Model):
    booklist = models.ForeignKey(BookList, on_delete=models.CASCADE)
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    order = models.PositiveIntegerField(default=0)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["booklist", "book"], name="unique_book_per_list"
            )
        ]
