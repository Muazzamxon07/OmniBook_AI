from collections import Counter

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Avg, Count
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_http_methods, require_POST

from .models import Book, Genre, Wishlist


def home(request):
    from apps.reviews.models import Review
    from django.contrib.auth import get_user_model
    featured = Book.objects.filter(is_featured=True).prefetch_related("authors")[:6]
    recent = Book.objects.order_by("-created_at").prefetch_related("authors")[:8]
    genres = Genre.objects.annotate(n=Count("books")).filter(n__gt=0).order_by("-n")[:8]
    stats = {
        "books":   Book.objects.count(),
        "reviews": Review.objects.count(),
        "users":   get_user_model().objects.count(),
        "genres":  Genre.objects.count(),
    }
    return render(
        request,
        "home.html",
        {"featured": featured, "recent": recent, "genres": genres, "stats": stats},
    )


def book_list(request):
    qs = Book.objects.prefetch_related("authors", "genres").annotate(avg=Avg("reviews__rating"))
    q = request.GET.get("q", "").strip()
    genre_slug = request.GET.get("genre", "").strip()

    if q:
        qs = qs.filter(
            Q(title__icontains=q)
            | Q(authors__name__icontains=q)
            | Q(description__icontains=q)
        ).distinct()
    if genre_slug:
        qs = qs.filter(genres__slug=genre_slug)

    genres = Genre.objects.order_by("name")
    return render(
        request,
        "books/list.html",
        {"books": qs, "q": q, "genres": genres, "active_genre": genre_slug},
    )


def book_detail(request, slug: str):
    book = get_object_or_404(
        Book.objects.prefetch_related("authors", "genres", "reviews__user", "reviews__tags"),
        slug=slug,
    )
    reviews = book.reviews.select_related("user").prefetch_related("tags").order_by("-created_at")

    # AI panel: sentiment breakdown + top auto-tags across reviews
    sentiment_counts = {"positive": 0, "neutral": 0, "negative": 0}
    tag_counter: Counter = Counter()
    for r in reviews:
        if r.sentiment in sentiment_counts:
            sentiment_counts[r.sentiment] += 1
        for t in r.tags.all():
            tag_counter[t.name] += 1
    total = sum(sentiment_counts.values())
    sentiment_pct = {
        k: (round(100 * v / total) if total else 0) for k, v in sentiment_counts.items()
    }
    top_tags = tag_counter.most_common(8)

    similar = (
        Book.objects.filter(genres__in=book.genres.all())
        .exclude(pk=book.pk)
        .distinct()[:4]
    )

    suggested_price = None
    try:
        from apps.ai_curator.services import predict_price
        suggested_price = predict_price(book)
    except Exception:
        pass

    is_wishlisted = (
        request.user.is_authenticated
        and Wishlist.objects.filter(user=request.user, book=book).exists()
    )

    return render(
        request,
        "books/detail.html",
        {
            "book": book,
            "reviews": reviews,
            "similar": similar,
            "sentiment_counts": sentiment_counts,
            "sentiment_pct": sentiment_pct,
            "top_tags": top_tags,
            "review_total": total,
            "suggested_price": suggested_price,
            "is_wishlisted": is_wishlisted,
        },
    )



@require_http_methods(["GET", "POST"])
def scan_cover(request):
    """Computer Vision: upload a book cover image → find matching book via OCR + semantic search."""
    results = []
    query = ""
    if request.method == "POST":
        img_file = request.FILES.get("cover_image")
        if not img_file:
            messages.error(request, "Rasm tanlanmadi.")
        else:
            try:
                from PIL import Image
                import io, re as _re

                image = Image.open(io.BytesIO(img_file.read())).convert("RGB")

                # Try OCR if pytesseract available, else CLIP-based text search
                extracted = ""
                try:
                    import pytesseract
                    extracted = pytesseract.image_to_string(image, lang="eng+uzb")
                except Exception:
                    pass

                if extracted.strip():
                    # Clean OCR text, use as search query
                    query = " ".join(_re.findall(r"[A-Za-zА-Яа-яʻʼЀ-ӿ-ÿ]+", extracted))[:200]
                else:
                    # Fallback: encode image with CLIP via sentence-transformers
                    try:
                        from sentence_transformers import SentenceTransformer
                        import numpy as np
                        clip = SentenceTransformer("clip-ViT-B-32")
                        img_vec = clip.encode(image, normalize_embeddings=True)
                        # Both image and text must use CLIP (same 512-dim space)
                        books_qs = Book.objects.prefetch_related("authors", "genres")
                        scored = []
                        for b in books_qs:
                            txt = f"{b.title} {b.description or b.title}"
                            txt_vec = clip.encode(txt, normalize_embeddings=True)
                            sc = float(img_vec @ txt_vec)
                            scored.append((sc, b))
                        scored.sort(reverse=True)
                        results = scored[:5]
                        if results:
                            query = results[0][1].title
                    except Exception as clip_exc:
                        messages.warning(request, f"Rasm tahlil qilib bo'lmadi: {clip_exc}")

                if query and not results:
                    from apps.ai_curator.services import semantic_search
                    results = semantic_search(query, top_k=5)

            except Exception as exc:
                messages.error(request, f"Xato: {exc}")

    return render(request, "books/scan.html", {"results": results, "query": query})


@login_required
@require_POST
def wishlist_toggle(request, slug: str):
    """Kitobni istaklar ro'yxatiga qo'shish/olib tashlash."""
    book = get_object_or_404(Book, slug=slug)
    obj, created = Wishlist.objects.get_or_create(user=request.user, book=book)
    if not created:
        obj.delete()
        messages.info(request, f"«{book.title}» istaklar ro'yxatidan olib tashlandi.")
    else:
        messages.success(request, f"«{book.title}» istaklar ro'yxatiga qo'shildi! ♡")
    return redirect(book.get_absolute_url())


@login_required
def wishlist_view(request):
    """Foydalanuvchining istaklar ro'yxati."""
    items = (
        Wishlist.objects.filter(user=request.user)
        .select_related("book")
        .prefetch_related("book__authors", "book__genres")
    )
    return render(request, "books/wishlist.html", {"items": items})

