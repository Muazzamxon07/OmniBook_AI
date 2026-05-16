from django.contrib import admin
from .models import BookEmbedding


@admin.register(BookEmbedding)
class BookEmbeddingAdmin(admin.ModelAdmin):
    list_display = ("book", "model_name", "updated_at")
    search_fields = ("book__title",)
