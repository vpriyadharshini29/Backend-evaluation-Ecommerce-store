from django.contrib import admin
from .models import Category, Product, Order, OrderItem
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin): list_display = ('name','slug')
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin): list_display = ('name','category','price','stock')
class OrderItemInline(admin.TabularInline): model = OrderItem; raw_id_fields = ('product',)
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id','first_name','email','created','paid'); inlines = [OrderItemInline]
