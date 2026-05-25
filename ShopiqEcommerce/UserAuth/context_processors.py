from .models import Category, Cart, Wishlist
from django.conf import settings

def main_categories(request):
    categories = Category.objects.filter(parent__isnull=True).order_by('name')
    return {'main_categories': categories}

def minicart_view(request):
    cart_items = []
    wislist_items = []

    if request.user.is_authenticated:
        cart_items = Cart.objects.filter(user=request.user).select_related('product', 'product_variation')
        wislist_items = Wishlist.objects.filter(user=request.user)
    else:
        cart_id = request.session.get('cart_id')
        if cart_id:
            cart_items = Cart.objects.filter(cart_id=cart_id).select_related('product', 'product_variation')

    # Calculate subtotal and total
    subtotal = sum(item.total_price for item in cart_items)
    total = subtotal  # Add shipping/tax logic if needed

    total_cart_items = len(cart_items)
    total_wislist_items = len(wislist_items)

    return {
        'user_cart_items': cart_items,
        'subtotal': subtotal,
        'total': total,
        'total_cart_items': total_cart_items,
        'total_wislist_items': total_wislist_items,
        'RAZORPAY_KEY_ID': settings.RAZORPAY_KEY_ID,
    }
   