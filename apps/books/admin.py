from django.contrib import admin
from .models import Author, Genre, Publisher, Book


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("name", "birth_year", "death_year")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    list_display = ("name", "city")
    search_fields = ("name",)


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "price", "stock", "condition", "is_featured", "publication_year")
    list_filter = ("condition", "is_featured", "genres", "language")
    search_fields = ("title", "isbn", "authors__name")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("authors", "genres")
    list_editable = ("price", "stock", "is_featured")
