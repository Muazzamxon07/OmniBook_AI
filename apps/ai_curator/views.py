from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from .models import BookEmbedding


@login_required
def collab_recommendations(request):
    """Collaborative filtering recommendations for the logged-in user."""
    try:
        from .services import collaborative_recommend
        results = collaborative_recommend(request.user, top_k=6)
    except Exception:
        results = []
    return render(request, "ai_curator/_collab.html", {"results": results})


def curator(request):
    indexed = BookEmbedding.objects.count()
    return render(request, "ai_curator/curator.html", {"indexed": indexed})


@require_http_methods(["GET", "POST"])
def search(request):
    query = (request.POST.get("q") or request.GET.get("q") or "").strip()
    indexed = BookEmbedding.objects.count()
    results: list = []
    error = ""
    if query:
        if indexed == 0:
            error = (
                "AI baza hali tayyor emas. Terminalda ishlatib koʻring: "
                "python manage.py embed_books"
            )
        else:
            try:
                from .services import semantic_search
                results = semantic_search(query, top_k=8)
            except Exception as exc:
                error = f"Modelni yuklab boʻlmadi: {exc}"
    return render(
        request,
        "ai_curator/_results.html",
        {"query": query, "results": results, "error": error, "indexed": indexed},
    )
