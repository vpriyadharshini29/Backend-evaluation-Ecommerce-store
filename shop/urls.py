from django.urls import path
from . import views
app_name = 'shop'
urlpatterns = [
    path('shop/', views.product_list, name='product_list'),
    path('shop/category/<slug:slug>/', views.product_list, name='product_list_by_category'),
    path('shop/<slug:slug>/', views.product_detail, name='product_detail'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('checkout/', views.order_create, name='order_create'),
    path('payment/success/', views.payment_success, name='payment_success'),
    path('invoice/<int:order_id>/', views.invoice_pdf, name='invoice_pdf'),
    # Dashboard URLs
    path('dashboard/', views.dashboard_home, name='dashboard_home'),
    path('dashboard/orders/', views.dashboard_orders, name='dashboard_orders'),
    path('dashboard/products/', views.dashboard_products, name='dashboard_products'),
]
