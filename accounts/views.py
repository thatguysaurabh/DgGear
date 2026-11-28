from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from orders.models import Order
from orders.promo import SIGNUP_PROMO_CODE, validate_promo


def _offer_signup_promo(request, user):
    promo, _ = validate_promo(SIGNUP_PROMO_CODE, user)
    if promo:
        messages.info(request, f'🎁 Use promo code {promo.code} at checkout to get {promo.discount_percent}% off your order!')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('store:home')
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created! Welcome to DGgear.')
            _offer_signup_promo(request, user)
            return redirect('store:home')
    else:
        form = UserCreationForm()
    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('store:home')
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            _offer_signup_promo(request, user)
            return redirect(request.GET.get('next', 'store:home'))
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('store:home')


@login_required
def profile_view(request):
    orders = Order.objects.filter(email=request.user.email).order_by('-created_at')
    return render(request, 'accounts/profile.html', {'orders': orders})
