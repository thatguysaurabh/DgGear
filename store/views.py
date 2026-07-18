from django.shortcuts import render, get_object_or_404
from .models import Product, Category


def home(request):
    featured = Product.objects.filter(is_active=True, is_featured=True)[:2]
    return render(request, 'store/home.html', {'featured_products': featured})


def shop(request):
    products = Product.objects.filter(is_active=True)
    category_slug = request.GET.get('category')
    selected_category = None
    if category_slug:
        selected_category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=selected_category)
    categories = Category.objects.all()
    return render(request, 'store/shop.html', {
        'products': products,
        'categories': categories,
        'selected_category': selected_category,
    })


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    related = Product.objects.filter(is_active=True).exclude(id=product.id)[:3]
    return render(request, 'store/product_detail.html', {
        'product': product,
        'related_products': related,
    })
