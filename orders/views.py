import json
import hmac
import hashlib

from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import Order, OrderItem
from store.models import Product


def _get_cart(request):
    return request.session.get('cart', {})


def _cart_total(cart):
    return sum(item['price'] * item['quantity'] for item in cart.values())


@login_required
def checkout(request):
    cart = _get_cart(request)
    if not cart:
        return redirect('cart:cart_detail')
    items = []
    total = 0
    for pid, item in cart.items():
        subtotal = item['price'] * item['quantity']
        total += subtotal
        items.append({**item, 'id': pid, 'subtotal': subtotal})
    return render(request, 'orders/checkout.html', {
        'items': items,
        'total': total,
        'razorpay_key': settings.RAZORPAY_KEY_ID,
    })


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

    total = _cart_total(cart)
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

    total = _cart_total(cart)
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
                'total': total,
                'razorpay_key': settings.RAZORPAY_KEY_ID,
            })

    order = Order.objects.create(
        name=request.POST['name'],
        email=request.POST['email'],
        phone=request.POST['phone'],
        address=request.POST['address'],
        city=request.POST['city'],
        state=request.POST['state'],
        pincode=request.POST['pincode'],
        total=total,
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
    request.session.modified = True
    return redirect('orders:confirmation', order_id=order.id)


def confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, 'orders/confirmation.html', {'order': order})
