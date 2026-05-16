from django.contrib import admin
from django.contrib.auth import get_user_model
from django.utils.html import format_html

from .models import Profile

User = get_user_model()


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "created_at")
    search_fields = ("user__username",)
    autocomplete_fields = ("user",)


def churn_badge(obj):
    try:
        from apps.ai_curator.services import churn_risk
        risk = churn_risk(obj)
        colors = {"high": "#c0392b", "medium": "#e67e22", "low": "#27ae60"}
        color = colors.get(risk["label"], "#999")
        return format_html(
            '<span style="color:{};font-weight:600">{}</span>'
            ' <small style="color:#888">{}</small>',
            color, risk["label"].upper(), risk["reason"],
        )
    except Exception:
        return "—"

churn_badge.short_description = "Churn riski"


class UserChurnAdmin(admin.ModelAdmin):
    list_display = ("username", "email", "last_login", "date_joined", churn_badge)
    search_fields = ("username", "email")
    list_filter = ("is_active",)
    ordering = ("-last_login",)


admin.site.unregister(User)
admin.site.register(User, UserChurnAdmin)
