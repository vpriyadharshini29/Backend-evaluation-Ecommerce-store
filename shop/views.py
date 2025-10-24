from django.shortcuts import render, get_object_or_404, redirect
from .models import Product, Category, Order, OrderItem
from .forms import OrderCreateForm
from django.conf import settings
import razorpay
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import io
from django.db.models import Sum
from datetime import datetime, timedelta

# ------------------ Product Views ------------------

def product_list(request, slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.all()
    if slug:
        category = get_object_or_404(Category, slug=slug)
        products = products.filter(category=category)
    return render(request, 'shop/product/list.html', {
        'category': category,
        'categories': categories,
        'products': products
    })


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    return render(request, 'shop/product/detail.html', {'product': product})


# ------------------ Cart Utilities ------------------

def _cart_get(request):
    return request.session.setdefault('cart', {})


def cart_add(request, product_id):
    cart = _cart_get(request)
    product = get_object_or_404(Product, id=product_id)
    item = cart.get(str(product.id), {'quantity': 0, 'price': str(product.price)})
    item['quantity'] = item.get('quantity', 0) + 1
    cart[str(product.id)] = item
    request.session.modified = True
    return redirect('shop:cart_detail')


def cart_remove(request, product_id):
    cart = _cart_get(request)
    if str(product_id) in cart:
        del cart[str(product_id)]
        request.session.modified = True
    return redirect('shop:cart_detail')


def cart_detail(request):
    cart = _cart_get(request)
    items = []
    total = 0
    for pid, data in cart.items():
        product = get_object_or_404(Product, id=int(pid))
        qty = data.get('quantity', 0)
        price = float(data.get('price'))
        subtotal = price * qty
        items.append({'product': product, 'quantity': qty, 'subtotal': subtotal})
        total += subtotal
    return render(request, 'shop/cart/detail.html', {'cart_items': items, 'total': total})


# ------------------ Order / Checkout Views ------------------

def order_create(request):
    cart = _cart_get(request)
    if not cart:
        return redirect('shop:product_list')

    # Check Razorpay availability
    razorpay_enabled = (
        hasattr(settings, 'RAZORPAY_KEY_ID') and getattr(settings, 'RAZORPAY_KEY_ID', '') != ''
    )

    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.save()
            total_amount = 0

            # Create order items
            for pid, data in cart.items():
                product = get_object_or_404(Product, id=int(pid))
                qty = data.get('quantity', 0)
                OrderItem.objects.create(order=order, product=product, price=product.price, quantity=qty)
                total_amount += float(product.price) * qty

            if razorpay_enabled:
                # ---- Razorpay Payment Flow ----
                client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
                razorpay_order = client.order.create(
                    dict(amount=int(total_amount * 100), currency='INR', payment_capture='1')
                )
                order.razorpay_order_id = razorpay_order.get('id')
                order.save()
                request.session['order_id'] = order.id

                return render(request, 'shop/payment/razorpay_checkout.html', {
                    'order': order,
                    'razorpay_key': settings.RAZORPAY_KEY_ID,
                    'amount': int(total_amount * 100)
                })
            else:
                # ---- Fallback: No Razorpay ----
                order.paid = True
                order.save()
                request.session['cart'] = {}  # clear cart
                return render(request, 'shop/payment/success.html', {'order': order})

    else:
        form = OrderCreateForm()

    return render(request, 'shop/order/create.html', {
        'form': form,
        'razorpay_enabled': razorpay_enabled
    })


@csrf_exempt
def payment_success(request):
    order_id = request.session.get('order_id')
    if not order_id:
        return redirect('shop:product_list')

    order = get_object_or_404(Order, id=order_id)
    order.paid = True
    order.razorpay_payment_id = request.POST.get('razorpay_payment_id', '')
    order.save()
    request.session['cart'] = {}
    return render(request, 'shop/payment/success.html', {'order': order})


# ------------------ Invoice (PDF) ------------------

def invoice_pdf(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)

    p.setFont('Helvetica-Bold', 14)
    p.drawString(50, 800, f"GST Invoice - Order #{order.id}")
    p.setFont('Helvetica', 10)
    p.drawString(50, 780, f"Name: {order.first_name} {order.last_name}")
    p.drawString(50, 765, f"Email: {order.email}")
    p.drawString(50, 750, f"Address: {order.address}, {order.city} - {order.postal_code}")

    y = 720
    p.drawString(50, y, "Product")
    p.drawString(300, y, "Qty")
    p.drawString(360, y, "Price")
    p.drawString(430, y, "Total")
    y -= 20

    total = 0
    for item in order.items.all():
        p.drawString(50, y, item.product.name[:40])
        p.drawString(300, y, str(item.quantity))
        p.drawString(360, y, str(item.price))
        line_total = item.quantity * float(item.price)
        p.drawString(430, y, f"{line_total:.2f}")
        total += line_total
        y -= 15

    p.drawString(360, y - 10, "Grand Total:")
    p.drawString(430, y - 10, f"{total:.2f}")
    p.showPage()
    p.save()
    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')


# ------------------ Dashboard ------------------

def dashboard_home(request):
    total_orders = Order.objects.count()
    total_revenue = Order.objects.filter(paid=True).aggregate(total=Sum('items__price'))['total'] or 0
    total_products = Product.objects.count()
    recent_orders = Order.objects.order_by('-created')[:6]

    today = datetime.now().date()
    dates, sales = [], []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        dates.append(day.strftime('%b %d'))
        day_sum = Order.objects.filter(created__date=day, paid=True).aggregate(total=Sum('items__price'))['total'] or 0
        sales.append(float(day_sum))

    return render(request, 'shop/dashboard/home.html', {
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'total_products': total_products,
        'recent_orders': recent_orders,
        'dates': dates,
        'sales': sales
    })


def dashboard_orders(request):
    orders = Order.objects.order_by('-created')[:100]
    return render(request, 'shop/dashboard/orders.html', {'orders': orders})


def dashboard_products(request):
    products = Product.objects.all()
    return render(request, 'shop/dashboard/products.html', {'products': products})
