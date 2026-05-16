from django.db import models

from apps.books.models import Book


class BookEmbedding(models.Model):
    """Stores semantic vector for a book. Populated by a management command later."""
    book = models.OneToOneField(Book, on_delete=models.CASCADE, related_name="embedding")
    vector = models.JSONField(default=list)
    model_name = models.CharField(max_length=120, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Embedding<{self.book}>"
