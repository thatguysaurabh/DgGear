from django.contrib import admin
from .models import Category, Product, ProductFeature


class ProductFeatureInline(admin.TabularInline):
    model = ProductFeature
    extra = 3


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'price', 'stock', 'is_active', 'is_featured']
    list_editable = ['price', 'stock', 'is_active', 'is_featured']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductFeatureInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('name',)}
