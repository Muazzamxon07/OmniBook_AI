from django.core.management.base import BaseCommand
from django.db import transaction

from apps.books.models import Book
from apps.ai_curator.models import BookEmbedding
from apps.ai_curator.services import get_model, book_text, MODEL_NAME


class Command(BaseCommand):
    help = "Generate or refresh sentence-transformer embeddings for all books."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force", action="store_true",
            help="Re-embed even books that already have embeddings.",
        )

    def handle(self, *args, **options):
        force = options["force"]
        books = list(Book.objects.prefetch_related("authors", "genres"))
        if not books:
            self.stdout.write(self.style.WARNING("No books in the database."))
            return

        if not force:
            existing = set(BookEmbedding.objects.values_list("book_id", flat=True))
            todo = [b for b in books if b.pk not in existing]
        else:
            todo = books

        if not todo:
            self.stdout.write(self.style.SUCCESS("All books already embedded. Use --force to refresh."))
            return

        self.stdout.write(f"Loading model {MODEL_NAME} ...")
        model = get_model()
        texts = [book_text(b) for b in todo]
        self.stdout.write(f"Encoding {len(todo)} books ...")
        vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=True)

        with transaction.atomic():
            for book, vec in zip(todo, vectors):
                BookEmbedding.objects.update_or_create(
                    book=book,
                    defaults={"vector": vec.tolist(), "model_name": MODEL_NAME},
                )
        self.stdout.write(self.style.SUCCESS(f"Indexed {len(todo)} books."))
