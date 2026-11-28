import json
import hmac
import hashlib

from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import Order, OrderItem
from .promo import SESSION_KEY, SIGNUP_PROMO_CODE, cart_totals, validate_promo
from store.models import Product


def _get_cart(request):
    return request.session.get('cart', {})


def _totals_json(totals):
    promo = totals['promo']
    return {
        'subtotal': str(totals['subtotal']),
        'discount': str(totals['discount']),
        'total': str(totals['total']),
        'code': promo.code if promo else '',
        'percent': promo.discount_percent if promo else 0,
    }


@login_required
def checkout(request):
    cart = _get_cart(request)
    if not cart:
        return redirect('cart:cart_detail')
    items = []
    for pid, item in cart.items():
        subtotal = item['price'] * item['quantity']
        items.append({**item, 'id': pid, 'subtotal': subtotal})
    totals = cart_totals(request)
    signup_promo = None
    if totals['promo'] is None:
        signup_promo, _ = validate_promo(SIGNUP_PROMO_CODE, request.user)
    return render(request, 'orders/checkout.html', {
        'items': items,
        **totals,
        'signup_promo': signup_promo,
        'razorpay_key': settings.RAZORPAY_KEY_ID,
    })


@login_required
@require_POST
def apply_promo(request):
    promo, error = validate_promo(request.POST.get('code'), request.user)
    if error:
        return JsonResponse({'error': error}, status=400)
    request.session[SESSION_KEY] = promo.code
    totals = cart_totals(request)
    return JsonResponse({**_totals_json(totals), 'message': f'{promo.code} applied — you save ₹{totals["discount"]}!'})


@login_required
@require_POST
def remove_promo(request):
    request.session.pop(SESSION_KEY, None)
    return JsonResponse(_totals_json(cart_totals(request)))


@login_required
@require_POST
def create_razorpay_order(request):
    """Creates a Razorpay order server-side and returns the order_id."""
    if not settings.RAZORPAY_KEY_ID:
        return JsonResponse({'error': 'Razorpay not configured'}, status=400)

    import razorpay
    cart = _get_cart(request)
    if not cart:
        return JsonResponse({'error': 'Cart is empty'}, status=400)

    total = cart_totals(request)['total']
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    rz_order = client.order.create({
        'amount': int(total * 100),  # paise
        'currency': 'INR',
        'payment_capture': 1,
    })
    return JsonResponse({'razorpay_order_id': rz_order['id'], 'amount': rz_order['amount']})


@login_required
@require_POST
def place_order(request):
    cart = _get_cart(request)
    if not cart:
        return redirect('cart:cart_detail')

    totals = cart_totals(request)
    promo = totals['promo']
    payment_method = request.POST.get('payment_method', 'cod')
    razorpay_payment_id = request.POST.get('razorpay_payment_id', '')
    razorpay_order_id = request.POST.get('razorpay_order_id', '')
    razorpay_signature = request.POST.get('razorpay_signature', '')

    # Verify Razorpay signature for online payments
    if payment_method == 'online' and settings.RAZORPAY_KEY_SECRET:
        expected = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode(),
            f'{razorpay_order_id}|{razorpay_payment_id}'.encode(),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, razorpay_signature):
            return render(request, 'orders/checkout.html', {
                'error': 'Payment verification failed. Please try again.',
                'items': [],
                **totals,
                'razorpay_key': settings.RAZORPAY_KEY_ID,
            })

    order = Order.objects.create(
        user=request.user,
        name=request.POST['name'],
        email=request.POST['email'],
        phone=request.POST['phone'],
        address=request.POST['address'],
        city=request.POST['city'],
        state=request.POST['state'],
        pincode=request.POST['pincode'],
        promo_code=promo.code if promo else '',
        discount=totals['discount'],
        total=totals['total'],
        razorpay_payment_id=razorpay_payment_id,
        razorpay_order_id=razorpay_order_id,
        payment_method=payment_method,
        is_paid=(payment_method == 'online' and bool(razorpay_payment_id)),
    )

    for pid, item in cart.items():
        try:
            product = Product.objects.get(id=int(pid))
        except Product.DoesNotExist:
            product = None
        OrderItem.objects.create(
            order=order,
            product=product,
            product_name=item['name'],
            price=item['price'],
            quantity=item['quantity'],
        )

    request.session['cart'] = {}
    request.session.pop(SESSION_KEY, None)
    request.session.modified = True
    return redirect('orders:confirmation', order_id=order.id)


def confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, 'orders/confirmation.html', {'order': order})
