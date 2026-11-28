from decimal import Decimal

from .models import Order, PromoCode

# Code handed to customers when they sign up or log in.
SIGNUP_PROMO_CODE = 'DGGEAR10'

SESSION_KEY = 'promo_code'


def validate_promo(code, user):
    """Return (promo, error) for a code entered by the given user."""
    code = (code or '').strip().upper()
    if not code:
        return None, 'Please enter a promo code.'
    promo = PromoCode.objects.filter(code=code, is_active=True).first()
    if promo is None:
        return None, 'This promo code is not valid.'
    if not user.is_authenticated:
        return None, 'Please sign in to use a promo code.'
    if promo.once_per_customer and Order.objects.filter(user=user, promo_code=promo.code).exists():
        return None, 'You have already used this promo code.'
    return promo, None


def cart_totals(request):
    """Subtotal, discount and payable total for the session cart, with any applied promo."""
    cart = request.session.get('cart', {})
    subtotal = sum((Decimal(str(item['price'])) * item['quantity'] for item in cart.values()), Decimal('0'))

    promo = None
    code = request.session.get(SESSION_KEY)
    if code:
        promo, _ = validate_promo(code, request.user)
        if promo is None:
            request.session.pop(SESSION_KEY, None)

    discount = Decimal('0.00')
    if promo:
        discount = (subtotal * promo.discount_percent / 100).quantize(Decimal('0.01'))
    return {
        'subtotal': subtotal.quantize(Decimal('0.01')),
        'discount': discount,
        'total': (subtotal - discount).quantize(Decimal('0.01')),
        'promo': promo,
    }
