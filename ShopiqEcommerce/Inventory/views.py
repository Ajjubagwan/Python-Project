from django.shortcuts import render, redirect
from .decorators import admin_required
from UserAuth.models import (User,Category, Product, ProductImage, ProductVariation, ClothingDetail,
                             ElectronicsDetail, MedicineDetail, ProductSize,ProductColor, 
                             Order, OrderItem, AddressDetails, InvoiceFile,Store)
from django.http import JsonResponse
import json
from datetime import date
from decimal import Decimal
import random
from django.http import HttpResponse
from datetime import datetime
from decimal import Decimal
from .utils import generate_pdf 
from django.contrib import messages
from django.core.files.base import ContentFile
from django.contrib.auth import get_user_model
User = get_user_model()

@admin_required
def dashboard(request):
    return render(request, 'inventory/dashboard.html')

def get_subcategories(request):
    parent_id = request.GET.get('parent_id')

    if parent_id:
        subcategories = Category.objects.filter(parent_id=parent_id)
        data = [{'id': sub.id, 'name': sub.name} for sub in subcategories]
    else:
        data = []

    return JsonResponse({'subcategories': data})

def add_product(request):
    main_category = Category.objects.filter(parent__isnull=True).order_by('name')
    product_color = ProductColor.objects.all()
    product_size = ProductSize.objects.all()

    context = {
        'main_category': main_category,
        'product_color':product_color,
        'product_size':product_size,

    }
    if request.method == 'POST':
        print('in the post: ', request.POST)
        # with transaction.atomic():
        try:
            authenticated_admin = User.objects.get(id=request.user.id)
            print('authenticated_admin: ',authenticated_admin)
            product_store = Store.objects.get(user=authenticated_admin)
            print('product store',product_store)
            # Create Product instance
            product = Product(
                name=request.POST['name'],
                description=request.POST.get('description', ''),
                base_price=request.POST['base_price'],
                discount_price=request.POST.get('discount_price', None),
                product_type=request.POST['product_type'],
                total_quantity=request.POST['total_quantity'],
                gst_charge=request.POST.get('gst_charge',0),
                shipping_charge=request.POST.get('shipping_charge',0),
                show_seller_address='show_seller_address' in request.POST,
                product_store = product_store,

            )
            product.save()
            category_ids = request.POST.getlist('categories')
            product.categories.set(category_ids)
            print('Product saved successfully')

            # Handle images
            color_images = request.FILES.getlist('color_image[]')  # Get all uploaded files
            image_colors = request.POST.getlist('image_color[]')  # Get all specified colors
            is_main_images = request.POST.getlist('is_main_image[]')  # Get all main image flags

            for index in range(len(color_images)):
                color_name = image_colors[index] if index < len(image_colors) else None
                try:
                    color_instance = ProductColor.objects.get(name__iexact=color_name)
                    print('color fount: ',color_instance)
                except ProductColor.DoesNotExist:
                    color_instance = ProductColor.objects.create(name=color_name)
                    print('color not found: ',color_instance)
                is_main = (index < len(is_main_images) and is_main_images[index] == 'on')

                product_image = ProductImage(
                    product=product,
                    image=color_images[index],
                    color=color_instance,
                    is_main=is_main
                )
                product_image.save()

            # Handle variations
            sizes = request.POST.getlist('product_size[]')
            colors = request.POST.getlist('product_color[]')
            quantities = request.POST.getlist('quantity[]')
            prices = request.POST.getlist('price[]')

            from itertools import zip_longest

            for size_name, color_name, quantity, price in zip_longest(sizes, colors, quantities, prices, fillvalue=None):
                if size_name is not None and color_name is not None and quantity is not None and price is not None:
                    try:
                        size_instance = ProductSize.objects.get(name__iexact=size_name)
                        print('size_instance: ',size_instance)
                    except ProductSize.DoesNotExist:
                        size_instance = ProductSize.objects.create(name=size_name,size_type=product.product_type)

                    # Get or create color (case-insensitive)
                    try:
                        color_instance = ProductColor.objects.get(name__iexact=color_name)
                    except ProductColor.DoesNotExist:
                        color_instance = ProductColor.objects.create(name=color_name)

                    variation = ProductVariation(
                        product=product,
                        size=size_instance,
                        color=color_instance,
                        stock=quantity,
                        price=price
                    )
                    variation.save()

            specifications_json = request.POST.get('specifications_json')
            if specifications_json:
                specifications = json.loads(specifications_json)
            else:
                specifications = {}

            # Save details based on product type
            if product.product_type == 'clothing':
                clothing_detail = ClothingDetail(
                    product=product,
                    gender=request.POST.get('gender'),
                    brand=request.POST.get('clothing_brand'),
                    material=request.POST.get('material'),
                    care_instructions=request.POST.get('care_instruction', ''),
                    specifications=specifications
                )
                clothing_detail.save()
            elif product.product_type == 'electronics':
                electronics_detail = ElectronicsDetail(
                    product=product,
                    brand=request.POST.get('brand'),
                    model_number=request.POST.get('model_number'),
                    specifications=specifications

                )
                electronics_detail.save()
            elif product.product_type == 'medicine':
                medicine_detail = MedicineDetail(
                    product=product,
                    manufacturer=request.POST.get('manufacturer'),
                    expiry_date=request.POST.get('expiry_date'),
                    dosage=request.POST.get('dosage'),
                    is_prescription_required='is_prescription_required' in request.POST,
                    specifications=specifications
                )
                medicine_detail.save()
            messages.success(request,'Product created successfully')
            return redirect('inventory:dashboard')
        
        except Exception as e:
            print(f"Error occurred: {e}")  # Log the error
            messages.error(request,f"An error occurred while saving the product.{e}")
            return render(request, 'inventory/products/addProduct.html',)
    
    return render(request, 'inventory/products/addProduct.html', context)  # Render the form again if not a POST request



def buy_product(request):
    if request.method == "POST":
        selected_variations = []
        total_amount = 0
        subtotal = Decimal('0.00')
        total_tax = Decimal('0.00')
        

        # Dynamically collect all variation_selected[] keys
        for key in request.POST:
            if 'variation_selected' in key:
                variation_ids = request.POST.getlist(key)
                for variation_id in variation_ids:
                    try:
                        variation = ProductVariation.objects.get(id=variation_id)
                        quantity = int(request.POST.get(f'quantity_{variation_id}', 1))
                        line_total = variation.price * quantity
                        subtotal += line_total


                        #  updated field
                        gst_percentage = variation.product.gst_charge or 0
                        gst_amount = (line_total * Decimal(gst_percentage) / 100).quantize(Decimal('0.01'))
                        total_tax += gst_amount
                        print('total_tax: ',total_tax)
                        # ------------
                        selected_variations.append({
                            'product_id': variation.product.id,
                            'name': variation.product.name,
                            'size': variation.size.name,
                            'color': variation.color.name,
                            'price': float(variation.price),
                            'quantity': quantity,
                            'total': float(variation.price * quantity),
                        })

                        # total_amount += variation.price * quantity

                    except ProductVariation.DoesNotExist:
                        continue

        total_amount = (subtotal + total_tax).quantize(Decimal('0.01'))
        print('total_amount: ',total_amount)
        # tax_rate = Decimal('0.093')  # 9.3%
        # tax = round(subtotal * tax_rate, 2)
        # shipping = Decimal('5.80')  # fixed shipping
        # total_amount = round(subtotal + tax + shipping, 2)

        # Collect address data
        address_data = {
            'full_name': request.POST.get('full_name'),
            'phone': request.POST.get('phone'),
            'email': request.POST.get('email'),
            'address_line1': request.POST.get('address_line1'),
            'address_line2': request.POST.get('address_line2'),
            'city': request.POST.get('city'),
            'state': request.POST.get('state'),
            'postal_code': request.POST.get('postal_code'),
            'country': request.POST.get('country', 'India'),
        }
        order_id = random.randint(100000, 999999)

        print('Selected Variations:', selected_variations)
        # Inside your POST block
        current_date = date.today().strftime('%d/%m/%Y')

        request.session['invoice_data'] = {
            'selected_variations': selected_variations,
            'address': address_data,
            'subtotal': float(subtotal),
            'tax': float(total_tax),
            'shipping': 0.0,
            'total_amount': float(total_amount),
            'order_id': order_id,
            'current_date': current_date,
        }

        return render(request, 'inventory/products/invoice.html', {
            'selected_variations': selected_variations,
            'total_amount': total_amount,
            'address': address_data,
            'subtotal': subtotal,
            'tax': float(total_tax),
            'shipping': 0.0,
            'total_amount': total_amount,
            'current_date':current_date,
            'order_id':order_id,
        })

    else:
        products = Product.objects.all()
        return render(request, 'inventory/products/buyProduct.html', {
            'products': products
        })


 # reusable function from utils.py


def generate_invoice(request):
    # Step 1: Get data from session
    invoice_data = request.session.get('invoice_data')
    print('invoice data: ',invoice_data)
    if not invoice_data:
        return HttpResponse("No invoice data found in session.")

    user = request.user if request.user.is_authenticated else None
    selected_variations = invoice_data.get('selected_variations', [])
    address_data = invoice_data['address']
    subtotal = Decimal(invoice_data['subtotal'])
    tax = Decimal(invoice_data['tax'])
    shipping = Decimal(invoice_data['shipping'])
    total_amount = Decimal(invoice_data['total_amount'])
    order_id = invoice_data['order_id']
    current_date = datetime.strptime(invoice_data['current_date'], '%d/%m/%Y').date()

    # Step 2: Save AddressDetails
    billing_address = AddressDetails.objects.create(
        user=user,
        full_name=address_data['full_name'],
        phone=address_data['phone'],
        email=address_data['email'],
        address_line1=address_data['address_line1'],
        address_line2=address_data['address_line2'],
        city=address_data['city'],
        state=address_data['state'],
        postal_code=address_data['postal_code'],
        country=address_data['country'],
        address_type='billing'
    )

    # Step 3: Use billing address as shipping for now
    shipping_address = billing_address

    print('createing orderr')
    # Step 4: Create the Order
    order = Order.objects.create(
        user=user,
        billing_address=billing_address,
        shipping_address=shipping_address,
        total_amount=total_amount,
        payment_method='offline',
        payment_status='paid',
        payment_id=f"OFF{order_id}",
        order_status='delivered',
        store_type='offline',
    )

    # Step 5: Create Order Items
    order_items = []
    for item in selected_variations:
        try:
            print("item['color']",item['color'])
            color_instance = ProductColor.objects.get(name__iexact=item['color'])
            size_instance = ProductSize.objects.get(name__iexact=item['size'])
            variation = ProductVariation.objects.get(
                product_id=item['product_id'],
                color=color_instance,
                size=size_instance,
            )
            
            quantity = int(item['quantity'])
            if variation.stock < quantity:
                return HttpResponse(f"Insufficient stock for variation {variation}.")
            variation.stock -= quantity
            variation.save()

            # Deduct quantity from main Product
            if variation.product.total_quantity < quantity:
                return HttpResponse(f"Insufficient stock for product {variation.product.name}.")
            variation.product.total_quantity -= quantity
            variation.product.save()

            order_item = OrderItem.objects.create(
                order=order,
                product=variation.product,
                variation=variation,
                quantity=item['quantity'],
                price=variation.price
            )
            order_item.total_price = (variation.price * item['quantity'])
            order_items.append(order_item)
        except ProductVariation.DoesNotExist:
            continue

    # Step 6: Prepare context for PDF
    context = {
        'order': order,
        'order_items': order_items,
        'billing_address': billing_address,
        'shipping_address': shipping_address,
        'subtotal': subtotal,
        'tax': tax,
        'shipping': shipping,
        'total_amount': total_amount,
        'current_date': current_date,
    }

    response = generate_pdf(
        template_path='inventory/products/invoicePdf.html',
        context=context,
        filename=f'invoice_{order.payment_id}.pdf'
    )
    if response:
        file_name = f'invoice_{order.order_id}.pdf'
        invoice_instance, created = InvoiceFile.objects.get_or_create(order=order)
        invoice_instance.file.save(file_name, ContentFile(response.getvalue()), save=True)
    # Step 8: Clear session data
    if 'invoice_data' in request.session:
        del request.session['invoice_data']

    return response

    # return redirect('inventory:dashboard')


def get_product_variations(request):
    product_id = request.GET.get('product_id')
    variations = ProductVariation.objects.filter(product_id=product_id)

    variation_data = []
    for var in variations:
        variation_data.append({
            'id': var.id,
            'size': var.size.name if var.size else None,
            'color': var.color.name if var.color else None,
            'stock': var.stock,
            'price': str(var.price),
        })

    return JsonResponse({'variations': variation_data})