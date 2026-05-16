def cart_summary(request):
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {"cart_count": 0, "cart_total": 0}
    try:
        cart = user.cart
    except Exception:
        return {"cart_count": 0, "cart_total": 0}
    return {"cart_count": cart.item_count, "cart_total": cart.total}
