from django.contrib import admin
from .models import Tag, Review, BookList, BookListItem


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "auto_extracted")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("book", "user", "rating", "sentiment", "created_at")
    list_filter = ("sentiment", "rating", "contains_spoiler")
    search_fields = ("book__title", "user__username", "text")
    autocomplete_fields = ("book", "user", "tags")


class BookListItemInline(admin.TabularInline):
    model = BookListItem
    extra = 1
    autocomplete_fields = ("book",)


@admin.register(BookList)
class BookListAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "is_public", "created_at")
    list_filter = ("is_public",)
    search_fields = ("name", "user__username")
    inlines = [BookListItemInline]
