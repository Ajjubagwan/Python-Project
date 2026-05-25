import logging
import uuid
from logging.handlers import TimedRotatingFileHandler
import mimetypes
import os
import glob
import re
import json, hmac, hashlib
import requests
import razorpay
from urllib.parse import urlencode
from datetime import datetime, timedelta, date
import random
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.paginator import Paginator
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.urls import reverse, resolve
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db.models import Prefetch
from django.utils.html import strip_tags
from django.contrib.sites.shortcuts import get_current_site
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import update_session_auth_hash
from django.shortcuts import render, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
from django.http import JsonResponse, HttpResponseBadRequest
from django.conf import settings
from .forms import (UserRegistrationForm, LoginForm, ForgotPasswordForm, OTPVerificationForm,ResetPasswordForm,
                    ProductReviewForm, ContactUsForm)
from .utils import send_email
from .models import (User, Category, Product, Cart, ProductVariation, Wishlist, ProductColor, ProductSize, ProductImage,
                     ProductReview, Order, OrderItem,AddressDetails,Order, InvoiceFile)
from django.db.models import Avg, Count
from .message import *
from django.views.decorators.http import require_POST
from Inventory.utils import generate_pdf
from django.http import HttpResponse
from django.template.loader import render_to_string
from decimal import Decimal
from Inventory.utils import generate_pdf  # Adjust if needed
from django.template.loader import get_template

from django.contrib.auth import get_user_model
User = get_user_model()

# Determine the base directory of your project
base_directory = os.path.dirname(os.path.abspath(__file__))

# Define the log directory relative to the base directory
log_directory = os.path.join(base_directory, 'users_log_files')
if not os.path.exists(log_directory):
    os.makedirs(log_directory)

# Define the log file path
log_file_path = os.path.join(log_directory, 'app.log')

# Set up the logger
user_logger = logging.getLogger('UserLogger')
user_logger.setLevel(logging.DEBUG)

# Create a TimedRotatingFileHandler that rotates daily and keeps 10 backups
handler = TimedRotatingFileHandler(log_file_path, when="midnight", interval=1, backupCount=10)
handler.suffix = "%Y-%m-%d"  
handler.setLevel(logging.DEBUG)

# Create a formatter and set it for the handler
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)

# Add the handler to the logger
user_logger.addHandler(handler)

# Function to clean up old log files and keep only the last 10 days
def cleanup_old_logs():
    log_files = glob.glob(os.path.join(log_directory, 'app.log.*'))
    ten_days_ago = datetime.now() - timedelta(days=10)
    for log_file in log_files:
        try:
            # Extract the date from the log file suffix
            date_str = os.path.basename(log_file).rsplit('.', 1)[-1]
            log_date = datetime.strptime(date_str, "%Y-%m-%d")
            if log_date < ten_days_ago:
                os.remove(log_file)
                user_logger.info(f"Deleted old log file: {log_file}")
        except Exception as e:
            # Log the error along with the traceback to show where it occurred
            import traceback
            user_logger.error(f"Error processing log file {log_file}: {e}\n{traceback.format_exc()}")

# Clean up old log files
cleanup_old_logs()

def user_signup(request):
    """
    Handle user signup.
    """
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            try:
                user = form.save(commit=False)
                user.is_active = False  # Deactivate account until it is verified
                user.save()

                current_site = get_current_site(request)
                mail_subject = 'Activate your account.'
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                verification_link = f"http://{current_site.domain}/users/activate/{uid}/{token}/"
                message = render_to_string('verificationEmail.html', {
                    'user': user,
                    'domain': current_site.domain,
                    'uid': uid,
                    'token': token,
                    'verification_link': verification_link,
                })

                send_email(mail_subject, message, [user.email])
                messages.success(request, verify_email)
                return redirect('user_login')
            except Exception as e:
                user_logger.error(f"An exception occurred during signup: {str(e)}")
                messages.error(request, f"An error occurred during signup: {e}")
        else:
            print(form.errors)
    else:
        form = UserRegistrationForm()
    return render(request, 'auth/signup.html', {'form': form})

def activate(request, uidb64, token):
    """
    Activate the user account.
    """
    try:
        # Decode the uid
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)

        # Check if the token is valid
        if default_token_generator.check_token(user, token):
            user.is_active = True  # Activate the user account
            user.save()
            login(request, user)  # Log the user in
            messages.success(request, 'Your account has been activated successfully!')
            return render(request,'success.html')
        else:
            messages.error(request, 'Activation link is invalid or has expired.')
            return redirect('activation_failed')  # Redirect to activation failed page
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        messages.error(request, 'Activation link is invalid or has expired.')
        return render(request,'activationInvalid.html')

def user_login(request):
    print('in the usr login function')
    if request.method == "POST":
        print('in the post')
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            remember = request.POST.get('remember')  # Check if 'remember' is in POST data
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                user = None

            if user is not None and not user.is_active:
                form.add_error('email', "Your email is not verified. Please check your email for the verification link.")
            else:
                user = authenticate(request, email=email, password=password)
                if user is not None:
                    print('User is not none')
                    login(request, user)
                    if remember:
                        request.session.set_expiry(1209600)  # 2 weeks
                    else:
                        request.session.set_expiry(0)  # Close browser
                    messages.success(request,logged_in)
                    # return redirect('home')
                    if user.role == 'admin':
                        return redirect('inventory:dashboard')  # Admin panel (limited)
                    else:
                        return redirect('home')
                else:
                    form.add_error('email', "User email or password does not match")
    else:
        form = LoginForm()
    return render(request, 'auth/login.html', {'form': form})

def home(request):
    return redirect('product_list')
    # return render(request,'home.html')

def google_authenticate(request):
    """
    Redirect to Google's OAuth 2.0 authorization endpoint.
    """
    auth_url = 'https://accounts.google.com/o/oauth2/auth'
    params = {
        'response_type': 'code',
        'client_id': settings.GOOGLE_CLIENT_ID,
        'redirect_uri': settings.GOOGLE_REDIRECT_URI,
        'scope': 'openid email profile',
        'access_type': 'offline',
        'prompt': 'consent',
    }
    url = f"{auth_url}?{'&'.join([f'{key}={value}' for key, value in params.items()])}"
    return redirect(url)

def google_callback(request):
    """
    Handles the callback from Google OAuth, logs user in, redirects to home.
    """
    code = request.GET.get('code')
    if not code:
        messages.error(request,'code not found')
        return redirect('user_login')
        # return redirect('/login?error=missing_code')

    # Exchange code for access token
    token_url = 'https://oauth2.googleapis.com/token'
    data = {
        'code': code,
        'client_id': settings.GOOGLE_CLIENT_ID,
        'client_secret': settings.GOOGLE_CLIENT_SECRET,
        'redirect_uri': settings.GOOGLE_REDIRECT_URI,
        'grant_type': 'authorization_code',
    }
    print('jai shri Ram')
    token_response = requests.post(token_url, data=data)
    if token_response.status_code != 200:
        messages.error(request,'Token failed')
        return redirect('user_login')
        # return redirect('/login?error=token_failed')

    access_token = token_response.json().get('access_token')
    if not access_token:
        messages.error(request,'Token not found')
        return redirect('user_login')
        # return redirect('/login?error=missing_token')

    # Get user info from Google
    user_info_url = 'https://www.googleapis.com/oauth2/v1/userinfo'
    headers = {'Authorization': f'Bearer {access_token}'}
    user_response = requests.get(user_info_url, headers=headers)
    if user_response.status_code != 200:
        messages.error(request,'user info not found')
        return redirect('user_login')
        # return redirect('/login?error=userinfo_failed')

    user_data = user_response.json()
    email = user_data.get('email')
    name = user_data.get('name', '').split()

    if not email:
        messages.error(request,'Email not found')
        return redirect('user_login')
        # return redirect('/login?error=no_email')

    # Create or get user
    user, created = User.objects.get_or_create(email=email, defaults={
        'first_name': name[0] if name else '',
        'last_name': name[1] if len(name) > 1 else ''
    })

    login(request, user)
    messages.success(request,logged_in)
    return redirect('home')


def facebook_authenticate(request):
    """
    Redirect to Facebook OAuth endpoint.
    """
    auth_url = 'https://www.facebook.com/v12.0/dialog/oauth'
    params = {
        'client_id': settings.FACEBOOK_APP_ID,
        'redirect_uri': settings.FACEBOOK_REDIRECT_URI,
        'scope': 'email',
        'response_type': 'code'
    }
    url = f"{auth_url}?{'&'.join([f'{key}={value}' for key, value in params.items()])}"
    return redirect(url)


def facebook_callback(request):
    """
    Handles Facebook OAuth callback and logs in the user.
    """
    code = request.GET.get('code')
    if not code:
        messages.error(request, 'Code not found')
        return redirect('user_login')

    # Exchange code for access token
    token_url = 'https://graph.facebook.com/v12.0/oauth/access_token'
    params = {
        'client_id': settings.FACEBOOK_APP_ID,
        'redirect_uri': settings.FACEBOOK_REDIRECT_URI,
        'client_secret': settings.FACEBOOK_APP_SECRET,
        'code': code,
    }

    token_response = requests.get(token_url, params=params)
    if token_response.status_code != 200:
        messages.error(request, 'Token exchange failed')
        return redirect('user_login')

    access_token = token_response.json().get('access_token')
    if not access_token:
        messages.error(request, 'Access token not found')
        return redirect('user_login')

    # Get user info from Facebook
    user_info_url = 'https://graph.facebook.com/me'
    user_info_params = {
        'fields': 'id,name,email',
        'access_token': access_token
    }
    user_response = requests.get(user_info_url, params=user_info_params)
    if user_response.status_code != 200:
        messages.error(request, 'User info fetch failed')
        return redirect('user_login')

    user_data = user_response.json()
    email = user_data.get('email')
    full_name = user_data.get('name', '')
    name_parts = full_name.split()

    if not email:
        messages.error(request, 'Email not found')
        return redirect('user_login')

    # Create or get the user
    user, created = User.objects.get_or_create(email=email, defaults={
        'username': email,
        'first_name': name_parts[0] if name_parts else '',
        'last_name': name_parts[1] if len(name_parts) > 1 else '',
    })

    login(request, user)
    messages.success(request, 'Logged in with Facebook successfully!')
    return redirect('home')


@login_required(login_url="user_login")
def user_logout(request):
    """
    Handle user logout.
    """
    try:
        logout(request)
        request.session.flush()
        messages.success(request, logout_user)
    except Exception as ex:
        messages.error(request, f'An error occurred during logout: {str(ex)}')
    return redirect('product_list')

def forgot_password(request):
    """
    Handle forgot Password and send otp to user's mail
    """
    if request.method == 'POST':
        form = ForgotPasswordForm(request.POST)
        if form.is_valid():
            try:
                print('form is valid')
                email = form.cleaned_data['email']
                otp = random.randint(100000, 999999)
                user = User.objects.get(email=email)
                message = render_to_string('auth/sendOTP.html', {
                    'user':user,
                    'otp':otp,
                })
                print('email sent')
                send_email('Reset Password', message, [email])
                print('email send')
                user.otp = otp
                user.otp_created_at = timezone.now()
                user.save()
                messages.success(request, otp_sent)
                print('before redirecting')
                # return redirect('forgot_password')
                return redirect(reverse('verify_otp') + f'?email={email}')
            except Exception as e:
                user_logger.error(f"An error occurred during forgot password: {str(e)}")
                messages.error(request, f"An error occurred during forgot password: {e}")
    else:
        form = ForgotPasswordForm()
    return render(request, 'auth/forgotPassword.html', {'form':form})


def verify_otp(request):
    """
    Handle request to verify the OTP
    """
    email = request.GET.get('email')
    if request.method == "POST":
        print('request-->',request.POST)
        form = OTPVerificationForm(request.POST)
        if form.is_valid():
            print('form not valid')
            try:
                user = User.objects.get(email=email)
                otp = form.cleaned_data['otp']
                if user.otp_created_at <= timezone.now()-timezone.timedelta(hours=1):
                    form.add_error('otp', otpexpired)
                elif user.otp == otp:
                    user.otp = None
                    user.save()
                    messages.success(request, otpverified)
                    return redirect(reverse('reset_password') + f'?email={email}')
                else:
                    form.add_error('otp', incorrectotp)
            except Exception as e:
                messages.error(request, f"An error occurred during verify OTP: {e}")
    else:
        form = OTPVerificationForm()
    return render(request, 'auth/verifyOTP.html', {'email':email, 'form':form})

def reset_password(request):
    """
    Handle Reset Password
    """
    email = request.GET.get('email')
    if request.method == 'POST':
        form = ResetPasswordForm(request.POST)
        if form.is_valid():
            try:
                new_password = form.cleaned_data['new_password']
                user = User.objects.get(email=email)
                user.set_password(new_password)
                user.save()
                messages.success(request, passwordreset)
                return redirect('user_login')
            except User.DoesNotExist:
                messages.error(request, email_exist)
            except Exception as e:
                messages.error(request, f"An error occurred while resetting the password: {e}")
        else:
            print(form.errors)
    else:
        form = ResetPasswordForm()
    return render(request, 'auth/resetPassword.html', {'email': email, 'form': form})

def category_products(request, id):
    category = get_object_or_404(Category, id=id)
    products = Product.objects.filter(category=category)
    return render(request, 'shop/category_products.html', {
        'category': category,
        'products': products
    })

@login_required(login_url="user_login")
def my_account(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product', 'items__variation')
    context = {
        'orders': orders
    }
    return render(request,'auth/myAccount.html',context)

def product_list(request):
    products_qs = Product.objects.annotate(
        average_rating=Avg('reviews__rating'),
        review_count=Count('reviews')
    ).prefetch_related('images', 'variations')

    price_min = request.GET.get('price_min')
    price_max = request.GET.get('price_max')

    if price_min:
        products_qs = products_qs.filter(base_price__gte=price_min)
    if price_max:
        products_qs = products_qs.filter(base_price__lte=price_max)

    for product in products_qs:
        avg = product.average_rating or 0
        product.full_stars = int(round(avg))
        product.empty_stars = 5 - product.full_stars

    paginator = Paginator(products_qs, 9)  # 9 products per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    wishlist_product_ids = []
    cart_items = []

    if request.user.is_authenticated:
        wishlist_product_ids = Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True)
        cart_items = Cart.objects.filter(user=request.user).values_list('product_id', flat=True)
    else:
        cart_id = request.session.get('cart_id')
        if cart_id:
            cart_items = Cart.objects.filter(cart_id=cart_id).values_list('product_id', flat=True)

    #  Category product count logic
    category_data = []
    try:
        all_main_categories = Category.objects.filter(parent__isnull=True)
        print('all_main_categories: ',all_main_categories)
        for cat in all_main_categories:
            children = Category.objects.filter(parent=cat)
            grandchildren = Category.objects.filter(parent__in=children)
            all_related_categories = [cat] + list(children) + list(grandchildren)

            # products_data = Product.objects.filter(category__in=all_related_categories).distinct()
            products_data = Product.objects.filter(categories__in=all_related_categories).distinct()

            category_data.append({
                'id': cat.id,
                'name': cat.name,
                'image': cat.image.url if cat.image else None,
                'product_count': products_data.count(),
            })
    except Exception as e:
        user_logger.error("Error preparing category product count", exc_info=True)

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        html = render_to_string('products/productCards.html', {
            'products': page_obj,
            'cart_items': cart_items,
            'wishlist_product_ids': wishlist_product_ids,
        }, request=request)
        
        return JsonResponse({'html': html, 'has_next': page_obj.has_next()})


    return render(request, 'products/productList.html', {
        'products': page_obj,
        'cart_items': cart_items,
        'wishlist_product_ids': wishlist_product_ids,
        'category_data': category_data,
    })

# def product_shop(request, category_id):
#     category = get_object_or_404(Category, id=category_id)
#     products = []
#     cart_items = []
#     category_data = []

#     try:
#         # Get all relevant categories: self, children, and grandchildren
#         if category.parent is None:
#             # Main category: include children & grandchildren
#             children = Category.objects.filter(parent=category)
#             grandchildren = Category.objects.filter(parent__in=children)
#             all_categories = [category] + list(children) + list(grandchildren)
#         else:
#             # Subcategory or lower level
#             all_categories = [category]

#         # Fetch products belonging to any of the selected categories
#         products = Product.objects.filter(
#             category__in=all_categories
#         ).prefetch_related('images', 'variations')

#         # Get cart items based on user or session
#         if request.user.is_authenticated:
#             cart_items = Cart.objects.filter(user=request.user).values_list('product_id', flat=True)
#         else:
#             cart_id = request.session.get('cart_id')
#             if cart_id:
#                 cart_items = Cart.objects.filter(cart_id=cart_id).values_list('product_id', flat=True)

#     except Exception as e:
#         user_logger.error(f"[product_shop] Error fetching products or cart: {e}", exc_info=True)

#     # Prepare list of main categories with product counts
#     try:
#         all_main_categories = Category.objects.filter(parent__isnull=True)

#         for cat in all_main_categories:
#             children = Category.objects.filter(parent=cat)
#             grandchildren = Category.objects.filter(parent__in=children)
#             all_related_categories = [cat] + list(children) + list(grandchildren)

#             product_count = Product.objects.filter(category__in=all_related_categories).count()

#             category_data.append({
#                 'id': cat.id,
#                 'name': cat.name,
#                 'image': cat.image.url if cat.image else None,
#                 'product_count': product_count,
#             })

#     except Exception as e:
#         user_logger.error("[product_shop] Error preparing category product counts", exc_info=True)

#     return render(request, 'products/shop.html', {
#         'category': category,
#         'products': products,
#         'cart_items': list(cart_items),
#         'category_data': category_data,
#     })


def get_all_descendants(category):
    descendants = []
    children = Category.objects.filter(parent=category)
    for child in children:
        descendants.append(child)
        descendants += get_all_descendants(child)
    return descendants

# def product_shop(request, category_id):
#     category = get_object_or_404(Category, id=category_id)
#     cart_items = []
#     wishlist_product_ids = []
#     category_data = []

#     try:
#         # Get all categories: self + all descendants (recursive)
#         all_categories = [category] + get_all_descendants(category)

#         # Fetch products with rating info
#         products_qs = Product.objects.filter(
#             categories__in=all_categories
#         ).annotate(
#             average_rating=Avg('reviews__rating'),
#             review_count=Count('reviews')
#         ).prefetch_related('images', 'variations')


#         price_min = request.GET.get('price_min')
#         price_max = request.GET.get('price_max')

#         if price_min:
#             products_qs = products_qs.filter(base_price__gte=price_min)
#         if price_max:
#             products_qs = products_qs.filter(base_price__lte=price_max)

#         for product in products_qs:
#             avg = product.average_rating or 0
#             product.full_stars = int(round(avg))
#             product.empty_stars = 5 - product.full_stars

#         # Paginate
#         paginator = Paginator(products_qs, 9)
#         page_number = request.GET.get('page')
#         page_obj = paginator.get_page(page_number)

#         # Wishlist / Cart
#         if request.user.is_authenticated:
#             wishlist_product_ids = Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True)
#             cart_items = Cart.objects.filter(user=request.user).values_list('product_id', flat=True)
#         else:
#             cart_id = request.session.get('cart_id')
#             if cart_id:
#                 cart_items = Cart.objects.filter(cart_id=cart_id).values_list('product_id', flat=True)

#         # Sidebar category data
#         all_main_categories = Category.objects.filter(parent__isnull=True)
#         for cat in all_main_categories:
#             children = Category.objects.filter(parent=cat)
#             grandchildren = Category.objects.filter(parent__in=children)
#             related_cats = [cat] + list(children) + list(grandchildren)
#             count = Product.objects.filter(categories__in=related_cats).distinct().count()

#             category_data.append({
#                 'id': cat.id,
#                 'name': cat.name,
#                 'image': cat.image.url if cat.image else None,
#                 'product_count': count,
#             })

#     except Exception as e:
#         user_logger.error("[product_shop] Error fetching data", exc_info=True)

#     # AJAX for infinite scroll
#     if request.headers.get('x-requested-with') == 'XMLHttpRequest':
#         view_mode = request.GET.get('view', 'grid')
#         template = 'products/productCards.html' if view_mode == 'grid' else 'products/productListCards.html'

#         html = render_to_string(template, {
#             'products': page_obj,
#             'cart_items': cart_items,
#             'wishlist_product_ids': wishlist_product_ids,
#         }, request=request)

#         return JsonResponse({'html': html, 'has_next': page_obj.has_next()})

#     return render(request, 'products/shop.html', {
#         'category': category,
#         'products': page_obj,
#         'cart_items': cart_items,
#         'wishlist_product_ids': wishlist_product_ids,
#         'category_data': category_data,
#     })


from django.db.models import Q, Avg, Count

# def product_shop(request, category_id):
#     category = get_object_or_404(Category, id=category_id)
#     cart_items = []
#     wishlist_product_ids = []
#     category_data = []

#     try:
#         # Get all categories: self + all descendants (recursive)
#         all_categories = [category] + get_all_descendants(category)

#         # Base queryset
#         products_qs = Product.objects.filter(
#             categories__in=all_categories
#         )

#         # 🔎 Apply search query if present
#         query = request.GET.get('q', '').strip()
#         if query:
#             products_qs = products_qs.filter(
#                 Q(name__icontains=query) |
#                 Q(description__icontains=query) |
#                 Q(categories__name__icontains=query) |
#                 Q(variations__color__name__icontains=query) |
#                 Q(variations__size__name__icontains=query)
#             ).distinct()

#         # Annotate ratings
#         products_qs = products_qs.annotate(
#             average_rating=Avg('reviews__rating'),
#             review_count=Count('reviews')
#         ).prefetch_related('images', 'variations')

#         # Price filters
#         price_min = request.GET.get('price_min')
#         price_max = request.GET.get('price_max')
#         if price_min:
#             products_qs = products_qs.filter(base_price__gte=price_min)
#         if price_max:
#             products_qs = products_qs.filter(base_price__lte=price_max)

#         # Add star ratings manually
#         for product in products_qs:
#             avg = product.average_rating or 0
#             product.full_stars = int(round(avg))
#             product.empty_stars = 5 - product.full_stars

#         # Pagination
#         paginator = Paginator(products_qs, 9)
#         page_number = request.GET.get('page')
#         page_obj = paginator.get_page(page_number)

#         # Wishlist / Cart
#         if request.user.is_authenticated:
#             wishlist_product_ids = Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True)
#             cart_items = Cart.objects.filter(user=request.user).values_list('product_id', flat=True)
#         else:
#             cart_id = request.session.get('cart_id')
#             if cart_id:
#                 cart_items = Cart.objects.filter(cart_id=cart_id).values_list('product_id', flat=True)

#         # Sidebar categories
#         all_main_categories = Category.objects.filter(parent__isnull=True)
#         for cat in all_main_categories:
#             children = Category.objects.filter(parent=cat)
#             grandchildren = Category.objects.filter(parent__in=children)
#             related_cats = [cat] + list(children) + list(grandchildren)
#             count = Product.objects.filter(categories__in=related_cats).distinct().count()

#             category_data.append({
#                 'id': cat.id,
#                 'name': cat.name,
#                 'image': cat.image.url if cat.image else None,
#                 'product_count': count,
#             })

#     except Exception as e:
#         user_logger.error("[product_shop] Error fetching data", exc_info=True)

#     # AJAX (infinite scroll)
#     if request.headers.get('x-requested-with') == 'XMLHttpRequest':
#         view_mode = request.GET.get('view', 'grid')
#         template = 'products/productCards.html' if view_mode == 'grid' else 'products/productListCards.html'

#         html = render_to_string(template, {
#             'products': page_obj,
#             'cart_items': cart_items,
#             'wishlist_product_ids': wishlist_product_ids,
#         }, request=request)

#         return JsonResponse({'html': html, 'has_next': page_obj.has_next()})

#     return render(request, 'products/shop.html', {
#         'category': category,
#         'products': page_obj,
#         'cart_items': cart_items,
#         'wishlist_product_ids': wishlist_product_ids,
#         'category_data': category_data,
#         'query': query,   # so you can show searched text in template
#     })



from django.shortcuts import get_object_or_404, render
from django.db.models import Q, Avg, Count
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.template.loader import render_to_string

def product_shop(request, category_id, query=None):
    category = get_object_or_404(Category, id=category_id)
    cart_items = []
    wishlist_product_ids = []
    category_data = []

    try:
        # Get all categories: self + all descendants
        all_categories = [category] + get_all_descendants(category)

        # Base queryset
        products_qs = Product.objects.filter(
            categories__in=all_categories
        )

        # 🔎 Apply search query (from path param or fallback GET param)
        if not query:  
            query = request.GET.get('q', '').strip()

        # if query:
        #     products_qs = products_qs.filter(
        #         Q(name__icontains=query) |
        #         Q(description__icontains=query) |
        #         Q(categories__name__icontains=query) |
        #         Q(variations__color__name__icontains=query) |
        #         Q(variations__size__name__icontains=query)
        #     ).distinct()

        if query:
            keywords = query.split()  # split "laptop ssd" -> ["laptop", "ssd"]

            # Start with empty Q object
            q_objects = Q()
            for word in keywords:
                q_objects &= (
                    Q(name__icontains=word) |
                    Q(description__icontains=word) |
                    Q(categories__name__icontains=word) |
                    Q(variations__color__name__icontains=word) |
                    Q(variations__size__name__icontains=word)
                )

            products_qs = products_qs.filter(q_objects).distinct()

        # Annotate ratings
        products_qs = products_qs.annotate(
            average_rating=Avg('reviews__rating'),
            review_count=Count('reviews')
        ).prefetch_related('images', 'variations')

        # Price filters
        price_min = request.GET.get('price_min')
        price_max = request.GET.get('price_max')
        if price_min:
            products_qs = products_qs.filter(base_price__gte=price_min)
        if price_max:
            products_qs = products_qs.filter(base_price__lte=price_max)

        # Add star ratings manually
        for product in products_qs:
            avg = product.average_rating or 0
            product.full_stars = int(round(avg))
            product.empty_stars = 5 - product.full_stars

        # Pagination
        paginator = Paginator(products_qs, 9)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)

        # Wishlist / Cart
        if request.user.is_authenticated:
            wishlist_product_ids = Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True)
            cart_items = Cart.objects.filter(user=request.user).values_list('product_id', flat=True)
        else:
            cart_id = request.session.get('cart_id')
            if cart_id:
                cart_items = Cart.objects.filter(cart_id=cart_id).values_list('product_id', flat=True)

        # Sidebar categories
        all_main_categories = Category.objects.filter(parent__isnull=True)
        for cat in all_main_categories:
            children = Category.objects.filter(parent=cat)
            grandchildren = Category.objects.filter(parent__in=children)
            related_cats = [cat] + list(children) + list(grandchildren)
            count = Product.objects.filter(categories__in=related_cats).distinct().count()

            category_data.append({
                'id': cat.id,
                'name': cat.name,
                'image': cat.image.url if cat.image else None,
                'product_count': count,
            })

    except Exception as e:
        user_logger.error("[product_shop] Error fetching data", exc_info=True)

    # AJAX (infinite scroll)
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        view_mode = request.GET.get('view', 'grid')
        template = 'products/productCards.html' if view_mode == 'grid' else 'products/productListCards.html'

        html = render_to_string(template, {
            'products': page_obj,
            'cart_items': cart_items,
            'wishlist_product_ids': wishlist_product_ids,
        }, request=request)

        return JsonResponse({'html': html, 'has_next': page_obj.has_next()})

    return render(request, 'products/shop.html', {
        'category': category,
        'products': page_obj,
        'cart_items': cart_items,
        'wishlist_product_ids': wishlist_product_ids,
        'category_data': category_data,
        'query': query,   # keeps searched term visible
    })




def product_detail(request, pk):
    try:
        product = get_object_or_404(Product, pk=pk)
    except Exception as e:
        user_logger.error(f"[product_detail] Failed to fetch product with ID {pk}: {e}", exc_info=True)
        return render(request, '404.html', status=404)

    try:
        # Get variations with related size and color
        variations = product.variations.select_related('color', 'size')
        
        print('variations: ',variations)
        # Collect color IDs for image filtering
        variation_color_ids = {variation.color_id for variation in variations if variation.color_id}
        print('variation_color_ids:',variation_color_ids)
        # Get images based on color mapping
        product_color_images = product.images.filter(color_id__in=variation_color_ids)
        product_images = product.images.select_related('color')
        main_image = product_images.filter(is_main=True).first() or product_images.first()

        print('product_color_image: ',product_color_images)
        # Group sizes by color
        sizes_by_color = defaultdict(list)
        for variation in variations:
            if variation.color and variation.size:
                size_data = {"id": variation.size.id, "name": variation.size.name}
                if size_data not in sizes_by_color[variation.color.id]:
                    sizes_by_color[variation.color.id].append(size_data)

        # Prepare price mapping for frontend JS
        price_by_color_size = {}
        for variation in variations:
            if variation.color and variation.size and variation.price:
                key = f"{variation.color.id}_{variation.size.id}"
                price_by_color_size[key] = float(variation.price)

        # Reviews and rating info
        reviews = ProductReview.objects.filter(product=product).order_by('-created_at')
        average_rating = reviews.aggregate(avg_rating=Avg('rating'))['avg_rating'] or 0
        total_reviews = reviews.count()

        full_stars = int(round(average_rating))
        empty_stars = 5 - full_stars

        # Wishlist & Cart logic
        wishlist_product_ids = None
        cart_items = []

        if request.user.is_authenticated:
            wishlist_product_ids = Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True)
            cart_items = Cart.objects.filter(user=request.user).values_list('product_id', flat=True)
        else:
            cart_id = request.session.get('cart_id')
            if cart_id:
                cart_items = Cart.objects.filter(cart_id=cart_id).values_list('product_id', flat=True)

        related_products = Product.objects.filter(
            categories__in=product.categories.all()  # match any shared category
        ).exclude(id=product.id).distinct().prefetch_related(
            Prefetch('images', queryset=ProductImage.objects.order_by('-is_main'))
        )[:10]

    except Exception as e:
        user_logger.error(f"[product_detail] Error preparing product detail data for product ID {pk}: {e}", exc_info=True)
        reviews = []
        average_rating = 0
        total_reviews = 0
        full_stars = 0
        empty_stars = 5
    
    context =  {
        'product': product,
        'product_images': product_images,
        'main_image': main_image,
        'variations': variations,
        'sizes_by_color': dict(sizes_by_color),
        'price_by_color_size': price_by_color_size,
        'product_color_images': product_color_images,
        'wishlist_product_ids': wishlist_product_ids,
        'cart_items': cart_items,
        'reviews': reviews,
        'average_rating': round(average_rating, 1),
        'total_reviews': total_reviews,
        'full_stars': full_stars,
        'empty_stars': empty_stars,
        'RAZORPAY_KEY_ID': settings.RAZORPAY_KEY_ID,
        'related_products': related_products,

    }

    return render(request, 'products/productDetail.html',context)

def add_to_cart(request, product_id):
    print('in the add to cart')
    product = get_object_or_404(Product, id=product_id)

    color_id = request.POST.get('selected_color')
    size_id = request.POST.get('selected_size')

    try:
        quantity = int(request.POST.get('quantity') or 1)
    except ValueError:
        quantity = 1

    # Fetch the specific variation based on product, color, and size
    try:
        print('in the try')
        variation = ProductVariation.objects.get(
            product=product,
            color_id=color_id,
            size_id=size_id
        )
    except ProductVariation.DoesNotExist:
        variation = None


    if not variation:
        variation = product.variations.first()

    if not variation:
        messages.error(request, "This product does not have any available variations.")
        return redirect('product_list')
        

    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(
            user=request.user,
            product=product,
            product_variation=variation,
            defaults={
                'quantity': quantity,
                'product_price': variation.price,
                'total_price': variation.price * quantity
            }
        )
        if not created:
            cart.quantity += quantity
            cart.total_price = cart.quantity * cart.product_price
            cart.save()

        Wishlist.objects.filter(user=request.user, product=product).delete()

    else:
        cart_id = request.session.get('cart_id', str(uuid.uuid4()))
        request.session['cart_id'] = cart_id

        cart, created = Cart.objects.get_or_create(
            cart_id=cart_id,
            product=product,
            product_variation=variation,
            defaults={
                'quantity': quantity,
                'product_price': variation.price,
                'total_price': variation.price * quantity
            }
        )
        if not created:
            cart.quantity += quantity
            cart.total_price = cart.quantity * cart.product_price
            cart.save()

    messages.success(request, f"{product.name} added to cart.")
    return redirect('product_list')

def remove_from_cart(request, cart_item_id):
    try:
        cart_item = get_object_or_404(Cart, id=cart_item_id)

        # Check if the item belongs to the current user/session
        if request.user.is_authenticated:
            if cart_item.user != request.user:
                messages.error(request, "You do not have permission to delete this cart item.")
                return redirect('product_shop')
        else:
            cart_id = request.session.get('cart_id')
            if cart_item.cart_id != cart_id:
                messages.error(request, "You do not have permission to delete this cart item.")
                return redirect('product_shop')

        cart_item.delete()
        messages.success(request, "Item removed from cart.")
    except Cart.DoesNotExist:
        messages.error(request, "Cart item not found.")

    return redirect(request.META.get('HTTP_REFERER', 'product_shop'))

def view_cart(request):
    if request.user.is_authenticated:
        cart_items = Cart.objects.filter(user=request.user).select_related('product', 'product_variation')
    else:
        cart_id = request.session.get('cart_id')
        if cart_id:
            cart_items = Cart.objects.filter(cart_id=cart_id).select_related('product', 'product_variation')
        else:
            cart_items = []

    total_amount = sum(item.total_price for item in cart_items)

    return render(request, 'products/viewCart.html', {
        'cart_items': cart_items,
        'total_amount': total_amount
    })

@login_required(login_url='user_login')
def wishlist(request):
    wishlist_items = Wishlist.objects.filter(user=request.user).select_related(
        'product', 'product_variation'
    ).prefetch_related('product__images')

    return render(request, 'products/wishlist.html', {
        'wishlist_items': wishlist_items
    })

@login_required(login_url='user_login')
def add_to_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    color_id = request.POST.get('wishlist_selected_color')
    size_id = request.POST.get('wishlist_selected_size')
    try:
        quantity = int(request.POST.get('wishlist_quantity') or 1)
    except ValueError:
        quantity = 1

    variation = None

    try:
        print('in the try')
        variation = ProductVariation.objects.get(
            product=product,
            color_id=color_id,
            size_id=size_id
            
        )
    except ProductVariation.DoesNotExist:
        variation = None


    if not variation:
        variation = product.variations.first()

    # Final fallback: if still no variation, show error
    if not variation:
        messages.error(request, "No valid product variation found to add to wishlist.")
        return redirect(request.META.get('HTTP_REFERER', '/'))

    wishlist_item, created = Wishlist.objects.get_or_create(
        user=request.user,
        product=product,
        product_variation=variation,
        quantity=quantity
    )

    if created:
        messages.success(request, f"{product.name} added to wishlist.")
    else:
        messages.info(request, f"{product.name} is already in your wishlist.")

    return redirect(request.META.get('HTTP_REFERER', '/'))



@login_required(login_url='user_login')
def address_detail(request):
    if request.method == 'POST':
        # Billing Address
        billing_data = {
            'full_name': request.POST.get('billing_full_name'),
            'email': request.POST.get('billing_email'),
            'phone': request.POST.get('billing_phone'),
            'address_line1': request.POST.get('billing_address_line1'),
            'address_line2': request.POST.get('billing_address_line2'),
            'city': request.POST.get('billing_city'),
            'state': request.POST.get('billing_state'),
            'postal_code': request.POST.get('billing_postal_code'),
            'country': request.POST.get('billing_country'),
        }

        # Shipping Address (optional)
        shipping_data = {}
        if request.POST.get('use_different_shipping'):
            use_different_shipping = True
            shipping_data = {
                'full_name': request.POST.get('shipping_full_name'),
                'email': request.POST.get('shipping_email'),
                'phone': request.POST.get('shipping_phone'),
                'address_line1': request.POST.get('shipping_address_line1'),
                'address_line2': request.POST.get('shipping_address_line2'),
                'city': request.POST.get('shipping_city'),
                'state': request.POST.get('shipping_state'),
                'postal_code': request.POST.get('shipping_postal_code'),
                'country': request.POST.get('shipping_country'),
            }

        # Product Info
        product_info = {
            'product_id': request.POST.get('product_id'),
            'color_id': request.POST.get('color_id'),
            'size_id': request.POST.get('size_id'),
            'quantity': int(request.POST.get('quantity') or 1),
            'product_name': request.POST.get('product_name'),
            'checkout_cart_items': request.POST.get('checkout_cart_items'),
        }

        use_different_shipping = False
        # Save all data in session
        request.session['billing_address'] = billing_data
        request.session['shipping_address'] = shipping_data
        request.session['product_info'] = product_info
        request.session['use_different_shipping']= use_different_shipping,
        return redirect('product_checkout') 

    elif request.method == 'GET':
        # Preload data for rendering the form
        product_id = request.GET.get('product_id')
        color_id = request.GET.get('color')
        size_id = request.GET.get('size')
        quantity = request.GET.get('quantity', 1)
        product_name = request.GET.get('product_name')
        checkout_cart_items = request.GET.get('checkout_cart_items')

        context = {}
        if product_id:
            context = {
                'product_id': product_id,
                'color_id': color_id,
                'size_id': size_id,
                'quantity': quantity,
                'product_name': product_name,
            }
        elif checkout_cart_items:
            context = {
                'checkout_cart_items': checkout_cart_items,
            }

        return render(request, 'products/addressDetail.html', context)

    return redirect('product_list')


@login_required
def product_checkout(request):
    print('in the product checkout')
    billing_address = request.session.get('billing_address', {})
    shipping_address = request.session.get('shipping_address', {})
    product_info = request.session.get('product_info', [])
    price_info = request.session.get('price_info', {})
    price_info = request.session.get('price_info', {})
    use_different_shipping = request.session.get('use_different_shipping', {})

    # Calculate pricing
    price_info = {}
    if product_info['product_id']:
        variation = ProductVariation.objects.filter(
            product_id=product_info.get('product_id'),
            color_id=product_info.get('color_id'),
            size_id=product_info.get('size_id')
        ).select_related('product', 'color', 'size').first()
        product_data = Product.objects.get(id=product_info.get('product_id'))

        if variation:
            unit_price =  variation.price
            quantity = int(product_info.get('quantity') or 1)
            subtotal = unit_price * quantity
            gst_percentage = product_data.gst_charge or 0
            tax = round(subtotal * (Decimal(gst_percentage) / 100), 2)
            shipping = Decimal(product_data.shipping_charge or 0)
            # tax_rate = Decimal('0.18')
            # shipping = Decimal('0.0') 
            total_amount = round(subtotal + tax + shipping, 2)
            price_info = {
                'unit_price': unit_price,
                'shipping':shipping,
                'tax':tax,
                'total_amount':total_amount,
                'subtotal': subtotal,
            }
            matching_image = variation.product.images.filter(color=variation.color).first()
            product_image = matching_image.image.url if matching_image else (
                    variation.product.images.first().image.url if variation.product.images.exists() else ''
            )
            checkout_product_info = {
                'checkout_cart_items': False,
                'product_name': variation.product.name,
                'variation': variation,
                'quantity': quantity,
                'product_image': matching_image.image.url if matching_image else variation.product.images.first().image.url,
            }
    else:
        # For cart case
        cart_items = Cart.objects.filter(user=request.user).select_related('product', 'product_variation')

        subtotal = Decimal('0.00')
        total_tax = Decimal('0.00')
        total_shipping = Decimal('0.00')
        for item in cart_items:
            variation = item.product_variation
            if variation:
                unit_price =  variation.price
                item.unit_price = unit_price
                item.total_price = unit_price * item.quantity
                item.color = variation.color.name if variation.color else ''
                item.size = variation.size.name if variation.size else ''
                item.product_name = variation.product.name
                # item.product_image = variation.product.images.first().image.url if variation.product.images.exists() else ''
                matching_image = variation.product.images.filter(color=variation.color).first()
                item.product_image = matching_image.image.url if matching_image else (
                    variation.product.images.first().image.url if variation.product.images.exists() else ''
                )
                # subtotal += item.total_price
                # tax_rate = Decimal('0.18')
                # tax = round(subtotal * tax_rate, 2)
                # shipping = Decimal('0.0') 
                # total_amount = round(subtotal + tax + shipping, 2)
                # price_info = {
                #     'subtotal': subtotal,
                #     'shipping':shipping,
                #     'total_amount':total_amount,
                #     'tax':tax,
                # }
                subtotal += item.total_price
                gst_percentage = variation.product.gst_charge or 0
                total_tax += (item.total_price * Decimal(gst_percentage) / 100).quantize(Decimal('0.01'))
                total_shipping += Decimal(variation.product.shipping_charge or 0)
                print('total_tax: ',total_tax)

        total_amount = (subtotal + total_tax + total_shipping).quantize(Decimal('0.01'))
        print('total_amount: ',total_amount)
        price_info = {
            'subtotal': subtotal,
            'shipping': total_shipping,
            'tax': total_tax,
            'total_amount': total_amount,
        }
        checkout_product_info = {
            'checkout_cart_items': True,
            'cart_items':cart_items,
        }
    return render(request, 'products/checkout.html', {
        'billing_address': billing_address,
        'shipping_address': shipping_address,
        'checkout_product_info': checkout_product_info,
        'price_info': price_info,
        'use_different_shipping':use_different_shipping,
    })



@login_required(login_url='user_login')
@require_POST
def create_razorpay_order(request):
    try:
        data = json.loads(request.body)
        user = request.user
        product_id = data.get('product_id')
        selected_color = data.get('selectedColor')
        selected_size = data.get('selectedSize')
        quantity = int(data.get('quantity') or 1)

        # billing_address = user.addresses.filter(address_type='billing').first()
        # shipping_address = user.addresses.filter(address_type='shipping').first()


        billing_data = data.get("billing_address")
        shipping_data = data.get("shipping_address")

        # Save billing address
        billing_address = AddressDetails.objects.create(
            user=user,
            full_name=billing_data["full_name"],
            phone=billing_data["phone"],
            email=billing_data["email"],
            address_line1=billing_data["address_line1"],
            address_line2=billing_data.get("address_line2", ""),
            city=billing_data["city"],
            state=billing_data["state"],
            postal_code=billing_data["postal_code"],
            country=billing_data["country"],
            address_type="billing"
        )

        # Save shipping address
        shipping_address = AddressDetails.objects.create(
            user=user,
            full_name=shipping_data["full_name"],
            phone=shipping_data["phone"],
            email=shipping_data["email"],
            address_line1=shipping_data["address_line1"],
            address_line2=shipping_data.get("address_line2", ""),
            city=shipping_data["city"],
            state=shipping_data["state"],
            postal_code=shipping_data["postal_code"],
            country=shipping_data["country"],
            address_type="shipping"
        )

        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

        # Single product buy logic
        if product_id and selected_color and selected_size:
            product = get_object_or_404(Product, id=product_id)
            variation = get_object_or_404(ProductVariation, product=product, color_id=selected_color, size_id=selected_size)


            unit_price = variation.price
            subtotal = unit_price * quantity

            gst_percentage = product.gst_charge or 0
            shipping_charge = product.shipping_charge or 0

            tax = round(subtotal * (Decimal(gst_percentage) / 100), 2)
            shipping = Decimal(shipping_charge)
            total_amount = round(subtotal + tax + shipping, 2)
            amount_in_paise = int(total_amount * 100)
            # Calculate tax and shipping
            # tax_rate = Decimal('0.18')  # 9.3%
            # tax = round(subtotal * tax_rate, 2)
            # shipping = Decimal('0.0') 
            # total_amount = round(subtotal + tax + shipping, 2)
            # amount = int(variation.price * quantity * 100)
            amount_in_paise = int(total_amount * 100)
            razorpay_order = client.order.create({
                "amount": amount_in_paise,
                "currency": "INR",
                "payment_capture": 1
            })
            order_id = random.randint(100000, 999999)
            order = Order.objects.create(
                user=user,
                billing_address=billing_address,
                shipping_address=shipping_address,
                payment_method="razorpay",
                payment_status="pending",
                payment_id=razorpay_order["id"],
                order_id = order_id,
                total_amount=total_amount,
                order_status="pending",
                store_type="online"
            )

            OrderItem.objects.create(
                order=order,
                product=product,
                variation=variation,
                quantity=quantity,
                price=variation.price
            )
            if variation.stock < quantity:
                return HttpResponse(f"Insufficient stock for variation {variation}.")
            variation.stock -= quantity
            variation.save()

            # Deduct quantity from main Product
            if variation.product.total_quantity < quantity:
                return HttpResponse(f"Insufficient stock for product {variation.product.name}.")
            variation.product.total_quantity -= quantity
            variation.product.save()
            return JsonResponse({
                "razorpay_order_id": razorpay_order["id"],
                "order_id": order.id,
                "amount": amount_in_paise,
            })

        else:
            cart_items = Cart.objects.filter(user=user)
            if not cart_items.exists():
                return JsonResponse({'error': 'No items in cart.'}, status=400)

            subtotal = Decimal('0.00')
            total_tax = Decimal('0.00')
            total_shipping = Decimal('0.00')

            for item in cart_items:
                print('before variation')
                variation = item.product_variation
                print('after: ',variation)
                if variation:
                    # unit_price = variation.price
                    # item.unit_price = unit_price
                    # item.total_price = unit_price * item.quantity
                    # subtotal += item.total_price

                    # gst_percentage = variation.product.gst_charge or 0
                    # shipping_charge = variation.product.shipping_charge or 0
                    # tax = round(item.total_price * (Decimal(gst_percentage) / 100), 2)
                    # total_tax += tax

                    # total_shipping += Decimal(shipping_charge)
                    unit_price = variation.price
                    item_total = unit_price * item.quantity
                    subtotal += item_total

                    gst_percentage = variation.product.gst_charge or 0
                    total_tax += (item_total * Decimal(gst_percentage) / 100).quantize(Decimal('0.01'))
                    total_shipping += Decimal(variation.product.shipping_charge or 0)

            # Final amounts
            # tax = round(subtotal * tax_rate, 2)
            # total_amount = round(subtotal + tax + shipping, 2)
            # amount_in_paise = int(total_amount * 100)

            # total_amount = round(subtotal + total_tax + total_shipping, 2)
            total_amount = (subtotal + total_tax + total_shipping).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

            amount_in_paise = int(total_amount * 100)

            print('total_amount: ',{
                "amount": amount_in_paise,
                "currency": "INR",
                "payment_capture": 1
            })
            razorpay_order = client.order.create({
                "amount": amount_in_paise,
                "currency": "INR",
                "payment_capture": 1
            })
            order_id = random.randint(100000, 999999)
            order = Order.objects.create(
                user=user,
                billing_address=billing_address,
                shipping_address=shipping_address,
                payment_method="razorpay",
                payment_status="pending",
                payment_id=razorpay_order["id"],
                order_id = order_id,
                total_amount=total_amount,
                order_status="pending",
                store_type="online"
            )
            print('print the items in cart')
            for item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    variation=item.product_variation,
                    quantity=item.quantity,
                    price=item.product_price
                )
                print('print the items in cart',item.product_variation)
                if item.product_variation.stock < item.quantity:
                    return HttpResponse(f"Insufficient stock for variation {variation}.")
                item.product_variation.stock -= quantity
                item.product_variation.save()
                print('dskjfdafdjkadsj')
                # Deduct quantity from main Product
                if item.product_variation.product.total_quantity < item.quantity:
                    return HttpResponse(f"Insufficient stock for product {variation.product.name}.")
                item.product_variation.product.total_quantity -= quantity
                item.product_variation.product.save()

            cart_items.delete()  # Optional: Clear cart after creating order

            return JsonResponse({
                "razorpay_order_id": razorpay_order["id"],
                "order_id": order.id,
                "amount": amount_in_paise
            })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required(login_url='user_login')
def payment_success(request):
    order_id = request.GET.get('order_id')
    payment_id = request.GET.get('payment_id')
    messages.success(request,'Order Placed Successfully')
    return redirect('product_list')


@csrf_exempt
def razorpay_webhook(request):
    print('in the webhook function')
    if request.method != "POST":
        return HttpResponseBadRequest("Invalid request method.")

    webhook_secret = settings.RAZORPAY_WEBHOOK_SECRET
    received_signature = request.headers.get('X-Razorpay-Signature')

    payload = request.body.decode()
    expected_signature = hmac.new(
        webhook_secret.encode(),
        msg=payload.encode(),
        digestmod=hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(received_signature, expected_signature):
        return HttpResponseBadRequest("Invalid signature")

    data = json.loads(payload)

    if data.get("event") == "payment.captured":
        try:
            payment_entity = data["payload"]["payment"]["entity"]
            razorpay_order_id = payment_entity.get("order_id")
            payment_id = payment_entity.get("id")

            # Fetch all orders matching this Razorpay order (cart or single)
            orders = Order.objects.filter(payment_id=razorpay_order_id, payment_status="pending")

            if not orders.exists():
                return JsonResponse({"error": "Order(s) not found."}, status=404)
            for order in orders:
                order.payment_id = payment_id
                order.payment_status = "paid"
                order.order_status = "confirmed"
                order.save()

            generate_invoice_for_order(request, order.id)
            return JsonResponse({"status": "Order(s) updated successfully."}, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"status": "Unhandled event type."}, status=200)


# -------------------------------



def generate_invoice_for_order(request, order_id):
    try:
        order = Order.objects.get(id=order_id)

        # Prepare order items and calculate total per item
        order_items = []
        subtotal = Decimal('0.00')
        print('in the generate invoice: ',order)
        for item in order.items.all():
            total_price = Decimal(item.quantity) * item.price
            subtotal += total_price
            item.total_price = total_price  # add dynamic attribute
            order_items.append(item)

        # Calculate totals
        tax = subtotal * Decimal('0.18')  # 18% GST
        shipping = Decimal('0.0')       # Flat shipping fee
        total_amount = subtotal + tax + shipping

        context = {
            'order': order,
            'order_items': order_items,
            'billing_address': order.billing_address,
            'shipping_address': order.shipping_address,
            'subtotal': subtotal,
            'tax': tax,
            'shipping': shipping,
            'total_amount': total_amount,
            'current_date': order.created_at.date(),
        }
        print('context: ',context)
        # Generate PDF (returns BytesIO)
        pdf_file = generate_pdf(
            template_path='inventory/products/invoicePdf.html',
            context=context,
            filename=f'invoice_{order.payment_id}.pdf'
        )
        print('after creating pdf')
        if pdf_file:
            file_name = f'invoice_{order.payment_id}.pdf'
            invoice_instance, created = InvoiceFile.objects.get_or_create(order=order)
            invoice_instance.file.save(file_name, ContentFile(pdf_file.getvalue()), save=True)

        print('before sending email')
        # Send email to the user
        subject = f"Invoice for Order #{order.id}"
        html_content = get_template('products/invoiceEmail.html').render(context)
        send_email(subject, html_content, [order.user.email], pdf_file=pdf_file, file_name=file_name)


        return HttpResponse("Invoice created, saved, and emailed.", status=200)

    except Order.DoesNotExist:
        return HttpResponse('Order not found', status=404)




# --------------------------------




@login_required(login_url='user_login')
def remove_from_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    Wishlist.objects.filter(user=request.user, product=product).delete()
    messages.success(request, f"{product.name} removed from your wishlist.")
    return redirect('product_list')

@csrf_exempt
def update_cart_quantity(request):
    if request.method == "POST":
        cart_id = request.POST.get("cart_id")
        action = request.POST.get("action")
        print('in the function ')
        if not cart_id or not cart_id.isdigit():
            return JsonResponse({"success": False, "error": "Invalid cart ID"})

        try:
            print('in the try')
            cart_item = Cart.objects.get(id=cart_id)
            if action == "increase":
                cart_item.quantity += 1
            elif action == "decrease":
                if cart_item.quantity > 1:
                    cart_item.quantity -= 1
            cart_item.total_price = cart_item.quantity * cart_item.product_price
            cart_item.save()

            cart_items = Cart.objects.filter(user=cart_item.user) if cart_item.user else Cart.objects.filter(cart_id=cart_item.cart_id)
            subtotal = sum(item.total_price for item in cart_items)
            total = subtotal  # Or include tax/shipping

            return JsonResponse({
                "success": True,
                "quantity": cart_item.quantity,
                "total_price": float(cart_item.total_price),
                "subtotal": float(subtotal),
                "total": float(total),
            })

        except Cart.DoesNotExist:
            return JsonResponse({"success": False, "error": "Cart item not found."})

    return JsonResponse({"success": False, "error": "Invalid request method"})

def clear_cart(request):
    if request.user.is_authenticated:
        Cart.objects.filter(user=request.user).delete()
    else:
        cart_id = request.session.get('cart_id')
        if cart_id:
            Cart.objects.filter(cart_id=cart_id).delete()
    messages.success(request, "Your cart has been cleared.")
    return redirect('view_cart') 


@login_required(login_url='user_login')
def submit_review(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    existing_review = ProductReview.objects.filter(product=product, user=request.user).first()

    if request.method == 'POST':
        # Pass the existing instance if it exists (for update)
        form = ProductReviewForm(request.POST, instance=existing_review)

        if form.is_valid():
            review = form.save(commit=False)
            review.product = product
            review.user = request.user
            review.save()

            if existing_review:
                messages.success(request, "Your review has been updated.")
            else:
                messages.success(request, "Your review has been submitted.")

            return redirect('product_detail', product.id)
        else:
            messages.error(request, "Please correct the errors below.")

    return redirect('product_detail', product.id)


def contact_us(request):
    if request.method == "POST":
        form = ContactUsForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Your message has been sent successfully!")
            return redirect('contact_us')  # change to your URL name
    else:
        form = ContactUsForm()

    return render(request, 'contactUs.html', {'form': form})

def about_us(request):
    return render(request, 'aboutUs.html')