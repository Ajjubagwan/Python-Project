from django.urls import path
from . import views

app_name = 'inventory'  

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('add-product/', views.add_product, name='add_product'),
    path('get-subcategories/', views.get_subcategories, name='get_subcategories'),
    path('buy-product/', views.buy_product, name='buy_product'),
    path('get-product-variations/', views.get_product_variations, name='get_product_variations'),
    path('generate-invoice/', views.generate_invoice, name='generate_invoice'),
    # path('create-product/', views.create_product, name='create_product'),
]   
