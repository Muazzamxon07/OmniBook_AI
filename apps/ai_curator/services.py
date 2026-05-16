"""Lazy-loaded AI services: embeddings, semantic search, keyword extraction, sentiment."""
from __future__ import annotations
import re
from functools import lru_cache
from typing import Iterable

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


@lru_cache(maxsize=1)
def get_model():
    """Load the multilingual sentence-transformer once per process."""
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL_NAME)


@lru_cache(maxsize=1)
def get_keyword_model():
    from keybert import KeyBERT
    return KeyBERT(model=get_model())


def encode(text: str) -> list[float]:
    model = get_model()
    vec = model.encode([text], normalize_embeddings=True)[0]
    return vec.tolist()


def cosine(a: Iterable[float], b: Iterable[float]) -> float:
    import numpy as np
    arr_a = np.asarray(a, dtype=float)
    arr_b = np.asarray(b, dtype=float)
    if arr_a.size == 0 or arr_b.size == 0:
        return 0.0
    # Both expected to be normalized; dot == cosine.
    return float(arr_a @ arr_b)


def book_text(book) -> str:
    """Compose a textual representation of a book used for embedding."""
    bits = [book.title]
    if book.subtitle:
        bits.append(book.subtitle)
    bits.extend(a.name for a in book.authors.all())
    bits.extend(g.name for g in book.genres.all())
    if book.description:
        bits.append(book.description)
    return " — ".join(b for b in bits if b)


def semantic_search(query: str, top_k: int = 8):
    """Return [(score, book), ...] sorted by descending similarity."""
    from .models import BookEmbedding
    qvec = encode(query)
    embeddings = list(
        BookEmbedding.objects.select_related("book").prefetch_related("book__authors")
    )
    if not embeddings:
        return []
    scored = [(cosine(qvec, e.vector), e.book) for e in embeddings]
    scored.sort(reverse=True, key=lambda pair: pair[0])
    return scored[:top_k]


def extract_keywords(text: str, top_n: int = 5) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    kb = get_keyword_model()
    pairs = kb.extract_keywords(
        text,
        top_n=top_n,
        keyphrase_ngram_range=(1, 2),
        stop_words=None,
        use_mmr=True,
        diversity=0.6,
    )
    return [p[0].lower() for p in pairs if p and p[0]]


# ---------- Lightweight lexicon-based sentiment (instant, offline) ----------

POSITIVE_WORDS = {
    # Uzbek
    "yaxshi", "ajoyib", "zoʻr", "zor", "goʻzal", "gozal", "sevimli", "bebaho",
    "ulkan", "muhim", "yodga", "umrlik", "kuchli", "buyuk", "dilbar",
    "maftunkor", "qiziqarli", "sehrli", "dadil", "umid", "mehrli",
    "yorqin", "samimiy", "donolik", "donishmand",
    # English
    "good", "great", "excellent", "love", "loved", "beautiful", "wonderful",
    "amazing", "perfect", "best", "brilliant", "masterpiece", "powerful",
    "moving", "enchanting", "stunning", "favorite",
    # Russian
    "хорош", "отлично", "люблю", "великолепно", "прекрасно",
}
NEGATIVE_WORDS = {
    "yomon", "zerikarli", "qoʻpol", "qopol", "iztirob", "ortiqcha",
    "tushunarsiz", "salbiy", "bemaza", "sust", "uzun", "cheklangan",
    "boring", "bad", "worst", "hate", "hated", "ugly", "disappointing",
    "weak", "tedious", "shallow", "predictable", "overrated",
    "плох", "ужасн", "скучн", "неинтересн",
}

_TOKEN_RE = re.compile(r"[\w\u02bc\u02bb\u2018\u2019\u0027]+", re.UNICODE)


def collaborative_recommend(user, top_k: int = 6):
    """User-based collaborative filtering.

    Returns [(score, book), ...] — books that similar users liked
    but the given user has not reviewed yet.
    """
    import numpy as np
    from apps.reviews.models import Review

    reviews = list(Review.objects.values("user_id", "book_id", "rating"))
    if not reviews:
        return []

    # Build user→book rating dict
    from collections import defaultdict
    user_ratings: dict[int, dict[int, float]] = defaultdict(dict)
    for r in reviews:
        user_ratings[r["user_id"]][r["book_id"]] = float(r["rating"])

    if user.pk not in user_ratings:
        return []

    all_books = sorted({r["book_id"] for r in reviews})
    book_idx = {b: i for i, b in enumerate(all_books)}
    n_books = len(all_books)

    def to_vec(ratings_dict):
        v = np.zeros(n_books)
        for bid, rating in ratings_dict.items():
            if bid in book_idx:
                v[book_idx[bid]] = rating
        return v

    target_vec = to_vec(user_ratings[user.pk])
    target_norm = np.linalg.norm(target_vec)
    if target_norm == 0:
        return []

    # Cosine similarity with every other user
    sims: list[tuple[float, int]] = []
    for uid, ratings in user_ratings.items():
        if uid == user.pk:
            continue
        v = to_vec(ratings)
        n = np.linalg.norm(v)
        if n == 0:
            continue
        sim = float(target_vec @ v) / (target_norm * n)
        sims.append((sim, uid))

    if not sims:
        return []

    sims.sort(reverse=True)
    top_users = [uid for _, uid in sims[:5]]

    # Aggregate scores for unseen books
    read_books = set(user_ratings[user.pk].keys())
    candidate_scores: dict[int, float] = defaultdict(float)
    for sim, uid in sims[:5]:
        for bid, rating in user_ratings[uid].items():
            if bid not in read_books:
                candidate_scores[bid] += sim * rating

    if not candidate_scores:
        return []

    ranked = sorted(candidate_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
    from apps.books.models import Book
    book_map = {b.pk: b for b in Book.objects.filter(pk__in=[bid for bid, _ in ranked])
                .prefetch_related("authors", "genres")}
    return [(score, book_map[bid]) for bid, score in ranked if bid in book_map]


def churn_risk(user) -> dict:
    """Predict churn risk for a user.

    Returns dict: {score: 0.0-1.0, label: 'high'|'medium'|'low', reason: str}
    Uses logistic-style scoring on behavioral features.
    """
    import datetime
    from django.utils import timezone

    now = timezone.now()
    days_since_join = (now - user.date_joined).days or 1
    days_since_login = (now - user.last_login).days if user.last_login else days_since_join
    review_count = user.reviews.count()
    order_count = user.orders.count()

    # Feature vector: normalised [0,1] scores where 1 = high risk
    login_score = min(days_since_login / 30.0, 1.0)          # >30 days no login → max risk
    review_score = max(0.0, 1.0 - review_count / 5.0)        # <5 reviews → higher risk
    order_score = max(0.0, 1.0 - order_count / 3.0)          # <3 orders → higher risk
    tenure_score = max(0.0, 1.0 - days_since_join / 90.0)    # new users are riskier early

    score = round(0.4 * login_score + 0.3 * review_score + 0.2 * order_score + 0.1 * tenure_score, 2)

    if score >= 0.65:
        label = "high"
        if days_since_login > 14:
            reason = f"{days_since_login} kun davomida tizimga kirmagan"
        elif review_count == 0:
            reason = "Hali birorta sharh yozmagan"
        else:
            reason = "Faollik past"
    elif score >= 0.35:
        label = "medium"
        reason = f"Oxirgi faollik {days_since_login} kun oldin"
    else:
        label = "low"
        reason = f"{review_count} ta sharh, {order_count} ta buyurtma"

    return {"score": score, "label": label, "reason": reason}


def predict_price(book) -> float | None:
    """Linear regression price prediction based on book features.

    Trains on all books with price > 0, returns suggested price for `book`.
    Returns None if not enough training data (<3 books).
    """
    import numpy as np
    from sklearn.linear_model import Ridge
    from apps.books.models import Book
    from django.db.models import Avg

    CONDITION_MAP = {"new": 1.0, "used": 0.5, "rare": 1.8}

    qs = list(
        Book.objects.filter(price__gt=0)
        .annotate(avg_rating=Avg("reviews__rating"))
        .values("pk", "pages", "publication_year", "condition", "price", "avg_rating")
    )
    if len(qs) < 3:
        return None

    import datetime
    current_year = datetime.date.today().year

    def featurize(row):
        pages = float(row.get("pages") or 300)
        age = current_year - float(row.get("publication_year") or current_year)
        cond = CONDITION_MAP.get(row.get("condition") or "new", 1.0)
        rating = float(row.get("avg_rating") or 3.5)
        return [pages, age, cond, rating]

    X = np.array([featurize(r) for r in qs])
    y = np.array([float(r["price"]) for r in qs])

    model = Ridge(alpha=1.0)
    model.fit(X, y)

    target_row = {
        "pages": book.pages,
        "publication_year": book.publication_year,
        "condition": book.condition,
        "avg_rating": book.average_rating,
    }
    pred = float(model.predict([featurize(target_row)])[0])
    return max(0.0, round(pred, -2))  # round to nearest 100


PHILOSOPHICAL_KEYWORDS = {
    "falsafa", "hayot", "maʼno", "vaqt", "olim", "ruh", "borliq",
    "haqiqat", "ozodlik", "baxt", "iztirob", "vujud", "tafakkur",
    "ong", "borlik", "yolg'izlik", "yolgizlik", "mohiyat", "maqsad",
    "philosophy", "existence", "consciousness", "meaning", "truth", "freedom",
    "death", "suffering", "soul", "reality", "identity", "purpose",
}

PHILOSOPHICAL_INSIGHTS = [
    "Dostoyevskiy aytganday: «Insonning buyukligi uning azob chekish qobiliyatida».",
    "Kamyu so'zi bilan: «Absurdni tan olish — bu hayotni to'liq yashashning boshlanishi».",
    "Nitsshe eslatadi: «O'zingni mag'lub qila olmasang, dushmaningni qanday yengasan?»",
    "Sartr yozganidek: «Inson o'z erkinligiga mahkum».",
    "Platon ko'rsatmoqchi: «Haqiqatni izlash — g'ordan chiqishga urinish».",
    "Spinoza ta'kidlaydi: «Barcha narsalar o'z tabiatiga muvofiq mavjud bo'lishga intiladi».",
    "Kant o'gitlaydi: «Yulduzli osmon ustimda, axloq qonuni ichimda».",
    "Budda ko'rsatdi: «Og'riq muqarrar, azob esa ixtiyoriy».",
    "Stoiklar dedi: «Sen tashqi voqealarni emas, ularga bo'lgan munosabatingni nazorat qila olasan».",
    "Konfutsiy ta'lim berdi: «Boshqalarni bilib olish — donolik; o'zingni bilib olish — ma'rifat».",
]


def generate_philosophical_insight(text: str) -> str:
    """Return a philosophical insight if the review text touches deep themes."""
    if not text or len(text.split()) < 15:
        return ""
    tokens = set(re.findall(r"[\wʼʻ‘’']+", text.lower()))
    if len(tokens & PHILOSOPHICAL_KEYWORDS) < 2:
        return ""
    import hashlib
    idx = int(hashlib.md5(text.encode()).hexdigest(), 16) % len(PHILOSOPHICAL_INSIGHTS)
    return PHILOSOPHICAL_INSIGHTS[idx]


def analyze_sentiment(text: str) -> tuple[str, float]:
    """Return (label, score) where score in [-1, 1]."""
    text = (text or "").strip()
    if not text:
        return ("neutral", 0.0)
    tokens = set(_TOKEN_RE.findall(text.lower()))

    def _matches(words: set[str]) -> int:
        n = 0
        for tok in tokens:
            for w in words:
                if tok.startswith(w):
                    n += 1
                    break
        return n

    pos = _matches(POSITIVE_WORDS)
    neg = _matches(NEGATIVE_WORDS)
    if pos == 0 and neg == 0:
        return ("neutral", 0.0)
    score = (pos - neg) / max(pos + neg, 1)
    if score > 0.2:
        return ("positive", score)
    if score < -0.2:
        return ("negative", score)
    return ("neutral", score)
