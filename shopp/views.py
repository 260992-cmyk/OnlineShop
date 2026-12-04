
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q
from django.db import transaction

from .models import Category, Product, Order, OrderItem


def home(request):
    # Показываем только главные категории
    categories = Category.objects.filter(
        parent__isnull=True
    )

    products = Product.objects.filter(
        is_available=True
    ).order_by('-created_at')

    return render(
        request,
        'home.html',
        {
            'categories': categories,
            'products': products
        }
    )


def category_detail(request, category_id):
    category = get_object_or_404(
        Category,
        id=category_id
    )

    # Получаем подкатегории
    subcategories = category.subcategories.all()

    # Получаем товары выбранной категории
    products = Product.objects.filter(
        category=category,
        is_available=True
    ).order_by('-created_at')

    return render(
        request,
        'category_detail.html',
        {
            'category': category,
            'subcategories': subcategories,
            'products': products
        }
    )


def product_detail(request, product_id):
    product = get_object_or_404(
        Product,
        id=product_id
    )

    return render(
        request,
        'product_detail.html',
        {
            'product': product
        }
    )


def search(request):
    query = request.GET.get('q', '').strip()

    products = Product.objects.filter(
        Q(name__icontains=query) |
        Q(description__icontains=query) |
        Q(brand__icontains=query),
        is_available=True
    )

    return render(
        request,
        'home.html',
        {
            'categories': Category.objects.filter(
                parent__isnull=True
            ),
            'products': products,
            'query': query
        }
    )


# КОРЗИНА

def add_to_cart(request, product_id):
    cart = request.session.get('cart', {})
    product_id = str(product_id)

    if product_id in cart:
        cart[product_id] += 1
    else:
        cart[product_id] = 1

    request.session['cart'] = cart

    return redirect('cart')


def cart(request):
    cart_data = request.session.get('cart', {})

    products = []
    total = 0

    for product_id, quantity in cart_data.items():
        product = get_object_or_404(
            Product,
            id=product_id
        )

        item_total = product.price * quantity
        total += item_total

        products.append({
            'product': product,
            'quantity': quantity,
            'item_total': item_total
        })

    return render(
        request,
        'cart.html',
        {
            'products': products,
            'total': total
        }
    )


def remove_from_cart(request, product_id):
    cart = request.session.get('cart', {})
    product_id = str(product_id)

    if product_id in cart:
        del cart[product_id]

    request.session['cart'] = cart

    return redirect('cart')


# ОФОРМЛЕНИЕ ЗАКАЗА

def checkout(request):
    cart_data = request.session.get('cart', {})

    if not cart_data:
        return redirect('cart')

    if request.method == 'POST':
        name = request.POST.get(
            'customer_name', ''
        ).strip()

        phone = request.POST.get(
            'phone', ''
        ).strip()

        address = request.POST.get(
            'address', ''
        ).strip()

        comment = request.POST.get(
            'comment', ''
        ).strip()

        if not name or not phone or not address:
            return render(
                request,
                'checkout.html',
                {
                    'error': 'Заполни имя, телефон и адрес доставки.'
                }
            )

        with transaction.atomic():
            order = Order.objects.create(
                customer_name=name,
                phone=phone,
                address=address,
                comment=comment
            )

            for product_id, quantity in cart_data.items():
                product = get_object_or_404(
                    Product,
                    id=product_id
                )

                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    price=product.price
                )

        request.session['cart'] = {}

        return render(
            request,
            'order_success.html',
            {
                'order': order
            }
        )

    return render(request, 'checkout.html')
