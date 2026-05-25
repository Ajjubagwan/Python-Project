import uuid
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from UserAuth.models import Cart  # Adjust to your actual app name

@receiver(user_logged_in)
def merge_cart_on_login(sender, user, request, **kwargs):
    cart_id = request.session.get('cart_id')
    print(f'[Signal] Merging guest cart for user: {user} with cart_id: {cart_id}')

    if not cart_id:
        return  # No guest cart exists in session

    # Get all guest cart items (from session)
    guest_cart_items = Cart.objects.filter(cart_id=cart_id, user=None)
    print(f'[Signal] Guest cart items found: {guest_cart_items.count()}')

    for guest_item in guest_cart_items:
        # Look for existing item in the user's cart with the same product + variation
        user_cart_item, created = Cart.objects.get_or_create(
            user=user,
            product=guest_item.product,
            product_variation=guest_item.product_variation,
            defaults={
                'quantity': guest_item.quantity,
                'product_price': guest_item.product_price,
                'total_price': guest_item.total_price
            }
        )

        if not created:
            # Merge quantities and update total price
            user_cart_item.quantity += guest_item.quantity
            user_cart_item.total_price = user_cart_item.quantity * user_cart_item.product_price
            user_cart_item.save()

    # Delete guest items now that they are merged
    guest_cart_items.delete()
    print(f'[Signal] Guest cart items successfully merged and deleted.')

    # Clear guest cart ID from session
    if 'cart_id' in request.session:
        del request.session['cart_id']
        print(f'[Signal] Cleared cart_id from session.')
