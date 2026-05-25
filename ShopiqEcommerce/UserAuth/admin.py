from django.contrib import admin
from .models import (User, Product, ProductImage, ProductSize, ProductColor, ProductVariation,Category, ClothingDetail, ElectronicsDetail, MedicineDetail, Cart, Wishlist, Order, OrderItem,AddressDetails,Store)

# Register your models here.
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('id','first_name','last_name','email')

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id','name','parent','created_at','updated_at')


# Inline for ProductImage
class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1  # number of empty image fields
    fields = ('image', 'color', 'is_main')

# Inline for ProductVariation
class ProductVariationInline(admin.TabularInline):
    model = ProductVariation
    extra = 1

    def formfield_for_foreignkey(self, db_field, request=None, **kwargs):
        field = super().formfield_for_foreignkey(db_field, request, **kwargs)
        if db_field.name == 'size' and hasattr(self, 'parent_object') and self.parent_object:
            product_type = self.parent_object.product_type
            field.queryset = field.queryset.filter(size_type=product_type)
        return field

    def get_formset(self, request, obj=None, **kwargs):
        self.parent_object = obj
        return super().get_formset(request, obj, **kwargs)


# Inline for Electronics, Clothing, Medicine Details
# class ElectronicsDetailInline(admin.StackedInline):
#     model = ElectronicsDetail
#     extra = 0

# class ClothingDetailInline(admin.StackedInline):
#     model = ClothingDetail
#     extra = 0

# class MedicineDetailInline(admin.StackedInline):
#     model = MedicineDetail
#     extra = 0

# # Product Admin
# @admin.register(Product)
# class ProductAdmin(admin.ModelAdmin):
#     list_display = ('name', 'product_type', 'category', 'base_price', 'created_at')
#     search_fields = ('name',)
#     list_filter = ('product_type', 'category')
#     inlines = [ProductImageInline, ProductVariationInline]

#     def get_inline_instances(self, request, obj=None):
#         inlines = super().get_inline_instances(request, obj)
#         if obj:
#             if obj.product_type == 'clothing':
#                 inlines.append(ClothingDetailInline(self.model, self.admin_site))
#             elif obj.product_type == 'electronics':
#                 inlines.append(ElectronicsDetailInline(self.model, self.admin_site))
#             elif obj.product_type == 'medicine':
#                 inlines.append(MedicineDetailInline(self.model, self.admin_site))
#         return inlines


class ElectronicsDetailInline(admin.TabularInline):
    model = ElectronicsDetail
    extra = 1  # Number of empty forms to display
# Inline for ClothingDetail
class ClothingDetailInline(admin.TabularInline):
    model = ClothingDetail
    extra = 1  # Number of empty forms to display
# Inline for MedicineDetail
class MedicineDetailInline(admin.TabularInline):
    model = MedicineDetail
    extra = 1  # Number of empty forms to display
# Product Admin
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'product_type', 'get_categories', 'base_price', 'created_at')
    search_fields = ('name',)
    list_filter = ('product_type', 'categories')
    inlines = [ProductImageInline, ProductVariationInline]

    def get_categories(self, obj):
        return ", ".join([c.name for c in obj.categories.all()])
    get_categories.short_description = 'Categories'
    def get_inline_instances(self, request, obj=None):
        inlines = super().get_inline_instances(request, obj)
        if obj:
            if obj.product_type == 'clothing':
                inlines.append(ClothingDetailInline(self.model, self.admin_site))
            elif obj.product_type == 'electronics':
                inlines.append(ElectronicsDetailInline(self.model, self.admin_site))
            elif obj.product_type == 'medicine':
                inlines.append(MedicineDetailInline(self.model, self.admin_site))
        return inlines


@admin.register(ProductSize)
class ProductSizeAdmin(admin.ModelAdmin):
    list_display = ('name', 'size_type', 'get_categories', 'created_at')
    list_filter = ('size_type',)
    search_fields = ('name',)
    filter_horizontal = ('categories',)  # Nice UI for ManyToMany selection in admin

    def get_categories(self, obj):
        return ", ".join([cat.name for cat in obj.categories.all()])
    get_categories.short_description = 'Categories'

@admin.register(ProductColor)
class ProductColorAdmin(admin.ModelAdmin):
    list_display = ('name', 'hex_code', 'created_at')
    search_fields = ('name', 'hex_code')


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ('product', 'color', 'is_main', 'created_at')
    list_filter = ('is_main', 'color')

@admin.register(ProductVariation)
class ProductVariationAdmin(admin.ModelAdmin):
    list_display = ('product', 'size', 'color', 'stock', 'price')
    list_filter = ('product', 'size', 'color')

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('id','user','product','cart_id')

@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('id','user','product')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id','user')

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('id','order')


@admin.register(AddressDetails)
class AddressDetailsAdmin(admin.ModelAdmin):
    list_display = ('id','address_type','user')

@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ('id','user','name','address_line1')