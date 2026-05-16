from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST, require_http_methods

from apps.books.models import Book
from .models import Cart, CartItem, Order, OrderItem


def _get_cart(user) -> Cart:
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


@login_required
def cart_view(request):
    cart = _get_cart(request.user)
    items = cart.items.select_related("book").prefetch_related("book__authors")
    return render(request, "orders/cart.html", {"cart": cart, "items": items})


@login_required
@require_POST
def add_to_cart(request, slug: str):
    book = get_object_or_404(Book, slug=slug)
    qty = max(1, int(request.POST.get("quantity") or 1))
    if book.stock <= 0:
        messages.error(request, f"\u00ab{book.title}\u00bb \u2014 hozircha omborda yo\u02bbq.")
        return redirect(book.get_absolute_url())

    cart = _get_cart(request.user)
    item, created = CartItem.objects.get_or_create(
        cart=cart, book=book, defaults={"quantity": qty}
    )
    if not created:
        item.quantity = min(item.quantity + qty, book.stock)
        item.save(update_fields=["quantity"])
    messages.success(
        request,
        f"\u00ab{book.title}\u00bb savatga qo\u02bbshildi ({item.quantity} dona).",
    )
    return redirect("orders:cart")


@login_required
@require_POST
def update_cart_item(request, item_id: int):
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    qty = int(request.POST.get("quantity") or 0)
    if qty <= 0:
        item.delete()
        messages.info(request, f"\u00ab{item.book.title}\u00bb savatdan olib tashlandi.")
    else:
        item.quantity = min(qty, item.book.stock or qty)
        item.save(update_fields=["quantity"])
        messages.success(request, "Savat yangilandi.")
    return redirect("orders:cart")


@login_required
@require_POST
def remove_from_cart(request, item_id: int):
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    title = item.book.title
    item.delete()
    messages.info(request, f"\u00ab{title}\u00bb savatdan olib tashlandi.")
    return redirect("orders:cart")


@login_required
@require_http_methods(["GET", "POST"])
def checkout(request):
    cart = _get_cart(request.user)
    items = list(cart.items.select_related("book"))
    if not items:
        messages.error(request, "Savatingiz bo\u02bbsh.")
        return redirect("orders:cart")

    if request.method == "POST":
        full_name = (request.POST.get("full_name") or "").strip()
        phone = (request.POST.get("phone") or "").strip()
        address = (request.POST.get("address") or "").strip()
        note = (request.POST.get("note") or "").strip()

        if not (full_name and phone and address):
            messages.error(request, "Iltimos barcha majburiy maydonlarni to\u02bbldiring.")
        else:
            with transaction.atomic():
                order = Order.objects.create(
                    user=request.user,
                    full_name=full_name,
                    phone=phone,
                    shipping_address=address,
                    note=note,
                    total=Decimal("0"),
                    status=Order.Status.CONFIRMED,
                )
                running = Decimal("0")
                for ci in items:
                    OrderItem.objects.create(
                        order=order,
                        book=ci.book,
                        title_snapshot=ci.book.title,
                        price=ci.book.price,
                        quantity=ci.quantity,
                    )
                    Book.objects.filter(pk=ci.book.pk).update(
                        stock=max(0, ci.book.stock - ci.quantity)
                    )
                    running += ci.subtotal
                order.total = running
                order.save(update_fields=["total"])
                cart.items.all().delete()
            messages.success(
                request,
                f"Buyurtmangiz qabul qilindi! Raqam: #{order.pk}",
            )
            return redirect("orders_history:detail", pk=order.pk)

    return render(
        request,
        "orders/checkout.html",
        {"cart": cart, "items": items},
    )


@login_required
def order_list(request):
    orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related("items")
        .order_by("-created_at")
    )
    return render(request, "orders/order_list.html", {"orders": orders})


@login_required
def order_detail(request, pk: int):
    order = get_object_or_404(
        Order.objects.prefetch_related("items__book"),
        pk=pk,
        user=request.user,
    )
    return render(request, "orders/order_detail.html", {"order": order})
