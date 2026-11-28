from django.db import migrations


def rename_forward(apps, schema_editor):
    PromoCode = apps.get_model('orders', 'PromoCode')
    Order = apps.get_model('orders', 'Order')
    if not PromoCode.objects.filter(code='DGGEAR10').exists():
        PromoCode.objects.filter(code='NEW10').update(code='DGGEAR10')
    PromoCode.objects.get_or_create(
        code='DGGEAR10',
        defaults={'discount_percent': 10, 'is_active': True, 'once_per_customer': True},
    )
    # Customers who already used NEW10 count as having used DGGEAR10.
    Order.objects.filter(promo_code='NEW10').update(promo_code='DGGEAR10')


def rename_backward(apps, schema_editor):
    apps.get_model('orders', 'PromoCode').objects.filter(code='DGGEAR10').update(code='NEW10')
    apps.get_model('orders', 'Order').objects.filter(promo_code='DGGEAR10').update(promo_code='NEW10')


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0005_add_new10_promo'),
    ]

    operations = [
        migrations.RunPython(rename_forward, rename_backward),
    ]
