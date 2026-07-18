from django.shortcuts import render
from orders.models import Order


def about(request):
    return render(request, 'pages/about.html')


def privacy_policy(request):
    return render(request, 'pages/privacy_policy.html')


def terms_conditions(request):
    return render(request, 'pages/terms_conditions.html')


def refund_policy(request):
    return render(request, 'pages/refund_policy.html')


def shipping_policy(request):
    return render(request, 'pages/shipping_policy.html')


def faq(request):
    return render(request, 'pages/faq.html')


def track_order(request):
    order = None
    error = None
    order_id = request.GET.get('order_id', '').strip()
    email = request.GET.get('email', '').strip()

    if order_id and email:
        try:
            order = Order.objects.get(id=int(order_id), email__iexact=email)
        except (Order.DoesNotExist, ValueError):
            error = 'No order found with that Order ID and email combination.'

    return render(request, 'pages/track_order.html', {
        'order': order,
        'error': error,
        'order_id': order_id,
        'email': email,
    })
