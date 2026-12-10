from django.contrib import admin

from .models import AppUser, Order, OrderItem, Product, ProductVariant


@admin.register(AppUser)
class AppUserAdmin(admin.ModelAdmin):
    list_display = ('login', 'full_name', 'role')
    list_filter = ('role',)
    search_fields = ('login', 'last_name', 'first_name')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('article', 'name', 'category', 'producer', 'base_price')
    list_filter = ('category',)
    search_fields = ('article', 'name', 'producer', 'description')


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ('product', 'variant', 'stock_quantity')
    search_fields = ('product__name', 'variant')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('number', 'date', 'client', 'total')
    list_filter = ('date',)
    search_fields = ('number', 'client__last_name')
    inlines = [OrderItemInline]
