from django import forms
from django.contrib.auth import login, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib import messages
from django.shortcuts import render, redirect

User = get_user_model()


class SimpleSignupForm(forms.Form):
    username = forms.CharField(
        label="Foydalanuvchi nomi",
        max_length=150,
        widget=forms.TextInput(attrs={"placeholder": "masalan: kitobxon99", "autofocus": True}),
    )
    password = forms.CharField(
        label="Parol",
        min_length=4,
        widget=forms.PasswordInput(attrs={"placeholder": "kamida 4 ta belgi"}),
    )
    password2 = forms.CharField(
        label="Parolni tasdiqlang",
        widget=forms.PasswordInput(attrs={"placeholder": "yuqoridagi parolni qaytaring"}),
    )

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Bu nom band. Boshqa nom tanlang.")
        return username

    def clean(self):
        data = super().clean()
        if data.get("password") and data.get("password2") and data["password"] != data["password2"]:
            self.add_error("password2", "Parollar mos kelmadi.")
        return data


class OmniLoginView(LoginView):
    template_name = "accounts/login.html"


class OmniLogoutView(LogoutView):
    next_page = "/"


def signup(request):
    if request.method == "POST":
        form = SimpleSignupForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password"],
            )
            login(request, user)
            return redirect("/")
    else:
        form = SimpleSignupForm()
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def profile_view(request):
    from .models import Profile, Address
    profile, _ = Profile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        action = request.POST.get("action", "edit_profile")

        # ── Profil tahrirlash ─────────────────────────────
        if action == "edit_profile":
            profile.bio = request.POST.get("bio", "").strip()
            avatar = request.FILES.get("avatar")
            if avatar:
                profile.avatar = avatar
            profile.save()
            messages.success(request, "Profil yangilandi!")

        # ── Manzil qo'shish ───────────────────────────────
        elif action == "add_address":
            full_name = request.POST.get("full_name", "").strip()
            phone     = request.POST.get("phone", "").strip()
            city      = request.POST.get("city", "").strip()
            region    = request.POST.get("region", "").strip()
            street    = request.POST.get("street_address", "").strip()
            if full_name and phone and street:
                Address.objects.create(
                    user=request.user,
                    full_name=full_name, phone=phone,
                    city=city, region=region,
                    street_address=street,
                    is_default=(request.user.addresses.count() == 0),
                )
                messages.success(request, "Yangi manzil saqlandi!")
            else:
                messages.error(request, "Iltimos to'liq ism, telefon va ko'cha manzilini kiriting.")

        # ── Manzil o'chirish ──────────────────────────────
        elif action == "delete_address":
            addr_id = request.POST.get("address_id")
            if addr_id:
                try:
                    addr = Address.objects.get(pk=addr_id, user=request.user)
                    was_default = addr.is_default
                    addr.delete()
                    if was_default:
                        first = request.user.addresses.first()
                        if first:
                            first.is_default = True
                            first.save()
                    messages.info(request, "Manzil o'chirildi.")
                except Address.DoesNotExist:
                    pass

        # ── Asosiy manzil belgilash ───────────────────────
        elif action == "set_default":
            addr_id = request.POST.get("address_id")
            if addr_id:
                request.user.addresses.all().update(is_default=False)
                Address.objects.filter(pk=addr_id, user=request.user).update(is_default=True)
                messages.success(request, "Asosiy manzil yangilandi.")

        return redirect("accounts:profile")

    addresses = request.user.addresses.all()
    orders    = request.user.orders.prefetch_related("items").order_by("-created_at")[:10]
    reviews   = request.user.reviews.select_related("book").order_by("-created_at")[:10]
    return render(request, "accounts/profile.html", {
        "profile":   profile,
        "addresses": addresses,
        "orders":    orders,
        "reviews":   reviews,
    })

