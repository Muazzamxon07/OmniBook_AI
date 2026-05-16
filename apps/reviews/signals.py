"""post_save hook: auto sentiment + philosophical insight."""
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Review

_OWN_FIELDS = {"sentiment", "sentiment_score", "philosophical_insight"}


@receiver(post_save, sender=Review)
def auto_analyze(sender, instance: Review, created: bool, **kwargs):
    update_fields = set(kwargs.get("update_fields") or [])
    if update_fields & _OWN_FIELDS:
        return  # avoid recursion
    if not instance.text.strip():
        return

    try:
        from apps.ai_curator.services import analyze_sentiment, generate_philosophical_insight
    except Exception:
        return

    updates = {}

    if not instance.sentiment:
        label, score = analyze_sentiment(instance.text)
        updates["sentiment"] = label
        updates["sentiment_score"] = score

    if not instance.philosophical_insight:
        insight = generate_philosophical_insight(instance.text)
        if insight:
            updates["philosophical_insight"] = insight

    if updates:
        Review.objects.filter(pk=instance.pk).update(**updates)
