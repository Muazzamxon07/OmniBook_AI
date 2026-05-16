from django.conf import settings
from django.db import models


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    favorite_genres = models.ManyToManyField(
        "books.Genre", blank=True, related_name="fans"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Profile<{self.user}>"


class Address(models.Model):
    """Foydalanuvchi yetkazib berish manzillari."""
    user           = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="addresses")
    full_name      = models.CharField(max_length=150, verbose_name="To'liq ism")
    phone          = models.CharField(max_length=30, verbose_name="Telefon")
    city           = models.CharField(max_length=100, blank=True, verbose_name="Shahar")
    region         = models.CharField(max_length=100, blank=True, verbose_name="Viloyat")
    street_address = models.TextField(verbose_name="Ko'cha manzil")
    is_default     = models.BooleanField(default=False, verbose_name="Asosiy manzil")
    created_at     = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "-created_at"]
        verbose_name = "Manzil"
        verbose_name_plural = "Manzillar"

    def __str__(self) -> str:
        return f"{self.full_name} — {self.city or self.street_address[:40]}"

