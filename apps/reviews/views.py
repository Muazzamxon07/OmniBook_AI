from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST

from apps.books.models import Book
from .models import Review


@login_required
@require_POST
def create_review(request, book_slug: str):
    book = get_object_or_404(Book, slug=book_slug)
    rating = request.POST.get("rating", "").strip()
    text = request.POST.get("text", "").strip()
    spoiler = bool(request.POST.get("spoiler"))

    if not rating:
        messages.error(request, "Iltimos baho qoʻying.")
        return redirect(book.get_absolute_url())

    review, created = Review.objects.update_or_create(
        book=book,
        user=request.user,
        defaults={
            "rating": rating,
            "text": text,
            "contains_spoiler": spoiler,
        },
    )
    messages.success(
        request,
        "Sharhingiz qoʻshildi." if created else "Sharhingiz yangilandi.",
    )
    return redirect(book.get_absolute_url())


def review_feed(request):
    reviews = (
        Review.objects.select_related("user", "book")
        .prefetch_related("book__authors")
        .order_by("-created_at")[:50]
    )
    return render(request, "reviews/feed.html", {"reviews": reviews})
