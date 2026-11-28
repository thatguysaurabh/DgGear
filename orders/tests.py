from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from store.models import Product
from .models import Order, PromoCode


@override_settings(RAZORPAY_KEY_ID='', RAZORPAY_KEY_SECRET='', ALLOWED_HOSTS=['testserver'])
class PromoCodeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('asha', password='pass12345!')
        self.product = Product.objects.create(name='Tracker', description='x', price=Decimal('2980'), stock=5)
        self.client.force_login(self.user)
        session = self.client.session
        session['cart'] = {str(self.product.id): {'name': 'Tracker', 'price': 2980.0, 'image': '', 'quantity': 1}}
        session.save()

    def place_order(self):
        return self.client.post(reverse('orders:place_order'), {
            'name': 'Asha', 'email': 'a@example.com', 'phone': '9999999999', 'address': 'Street',
            'city': 'Pune', 'state': 'Maharashtra', 'pincode': '411001', 'payment_method': 'cod',
        })

    def test_dggear10_seeded(self):
        self.assertTrue(PromoCode.objects.filter(code='DGGEAR10', discount_percent=10, is_active=True).exists())

    def test_apply_new10_reduces_total_by_10_percent(self):
        r = self.client.post(reverse('orders:apply_promo'), {'code': 'dggear10'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['discount'], '298.00')
        self.assertEqual(r.json()['total'], '2682.00')

        self.place_order()
        order = Order.objects.get()
        self.assertEqual(order.total, Decimal('2682.00'))
        self.assertEqual(order.discount, Decimal('298.00'))
        self.assertEqual(order.promo_code, 'DGGEAR10')
        self.assertEqual(order.user, self.user)

    def test_no_promo_charges_full_price(self):
        self.place_order()
        self.assertEqual(Order.objects.get().total, Decimal('2980.00'))

    def test_invalid_code_rejected(self):
        r = self.client.post(reverse('orders:apply_promo'), {'code': 'FAKE'})
        self.assertEqual(r.status_code, 400)
        self.assertIn('not valid', r.json()['error'])

    def test_dggear10_only_once_per_customer(self):
        self.client.post(reverse('orders:apply_promo'), {'code': 'DGGEAR10'})
        self.place_order()
        r = self.client.post(reverse('orders:apply_promo'), {'code': 'DGGEAR10'})
        self.assertEqual(r.status_code, 400)
        self.assertIn('already used', r.json()['error'])

    def test_remove_promo_restores_total(self):
        self.client.post(reverse('orders:apply_promo'), {'code': 'DGGEAR10'})
        r = self.client.post(reverse('orders:remove_promo'))
        self.assertEqual(r.json()['total'], '2980.00')

    def test_checkout_shows_promo_box_and_welcome_code(self):
        r = self.client.get(reverse('orders:checkout'))
        self.assertContains(r, 'Have a promo code?')
        self.assertContains(r, 'Your welcome code')

    def test_login_message_offers_code(self):
        self.client.logout()
        r = self.client.post(reverse('accounts:login'), {'username': 'asha', 'password': 'pass12345!'}, follow=True)
        self.assertContains(r, 'DGGEAR10')
