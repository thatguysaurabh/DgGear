from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from store.models import Product


def _get_cart(request):
    return request.session.get('cart', {})


def _save_cart(request, cart):
    request.session['cart'] = cart
    request.session.modified = True


def cart_detail(request):
    cart = _get_cart(request)
    items = []
    total = 0
    for pid, item in cart.items():
        subtotal = item['price'] * item['quantity']
        total += subtotal
        items.append({**item, 'id': pid, 'subtotal': subtotal})
    return render(request, 'cart/cart.html', {'items': items, 'total': total})


def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    cart = _get_cart(request)
    pid = str(product_id)
    if pid in cart:
        cart[pid]['quantity'] += 1
    else:
        cart[pid] = {
            'name': product.name,
            'price': float(product.price),
            'image': product.image.url if product.image else '',
            'quantity': 1,
        }
    _save_cart(request, cart)
    messages.success(request, f'"{product.name}" added to cart.')
    return redirect(request.META.get('HTTP_REFERER', 'store:shop'))


def remove_from_cart(request, product_id):
    cart = _get_cart(request)
    cart.pop(str(product_id), None)
    _save_cart(request, cart)
    return redirect('cart:cart_detail')


def update_cart(request, product_id):
    cart = _get_cart(request)
    pid = str(product_id)
    quantity = int(request.POST.get('quantity', 1))
    if pid in cart:
        if quantity < 1:
            cart.pop(pid)
        else:
            cart[pid]['quantity'] = quantity
    _save_cart(request, cart)
    return redirect('cart:cart_detail')
