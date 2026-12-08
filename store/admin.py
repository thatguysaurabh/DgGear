
from django.contrib import admin
from .models import Category, Product, ProductFeature, ProductImage


class ProductFeatureInline(admin.TabularInline):
    model = ProductFeature
    extra = 3


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 2


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'price', 'stock', 'is_active', 'is_featured']
    list_editable = ['price', 'stock', 'is_active', 'is_featured']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductFeatureInline, ProductImageInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('name',)}
