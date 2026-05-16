from django.core.management.base import BaseCommand

from apps.reviews.models import Review, Tag


class Command(BaseCommand):
    help = "Backfill sentiment and auto-extracted keyword tags for existing reviews."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=0, help="Max reviews to process.")

    def handle(self, *args, **options):
        from apps.ai_curator.services import analyze_sentiment, extract_keywords

        qs = Review.objects.all().order_by("-created_at")
        if options["limit"]:
            qs = qs[: options["limit"]]

        n = 0
        for r in qs:
            if not r.text.strip():
                continue
            label, score = analyze_sentiment(r.text)
            r.sentiment = label
            r.sentiment_score = score
            r.save(update_fields=["sentiment", "sentiment_score"])
            try:
                kws = extract_keywords(r.text, top_n=4)
            except Exception as exc:
                self.stdout.write(self.style.WARNING(f"keyword extraction skipped: {exc}"))
                kws = []
            for kw in kws:
                tag, _ = Tag.objects.get_or_create(
                    name=kw[:60].strip(),
                    defaults={"auto_extracted": True},
                )
                r.tags.add(tag)
            n += 1
            self.stdout.write(f"  ~ {r.book.title}: {label} ({score:+.2f}) tags={kws}")

        self.stdout.write(self.style.SUCCESS(f"Analyzed {n} reviews."))
