
from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.contrib.auth.hashers import make_password
from .message import email_exist, incorrectConfirmPassword, passwordnotmatch
from .models import ProductReview, ContactUs
from django.contrib.auth import get_user_model
User = get_user_model()

class UserRegistrationForm(forms.ModelForm):
    confirm_password = forms.CharField(error_messages={'required':'The confirm password field is Required'},widget=forms.PasswordInput(), required=True)
    password = forms.CharField(error_messages={'required':'The password field is Required'},widget=forms.PasswordInput(), required=True)
    first_name = forms.CharField(error_messages ={'required':'The first name field is Requried'},widget=forms.TextInput(attrs={'required': 'required'}))
    address = forms.CharField(error_messages ={'required':'The address field is Requried'},widget=forms.TextInput(attrs={'required': 'required'}))
    last_name = forms.CharField(error_messages ={'required':'The last name field is Requried'},widget=forms.TextInput(attrs={'required': 'required'}))
    email = forms.EmailField(error_messages ={'required':'The email field is Requried'},widget=forms.EmailInput())

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'address', 'password', 'confirm_password']

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Passwords do not match.")
        
        if password:
            if len(password) < 8:
                raise ValidationError("Password must be at least 8 characters long.")
            if not any(char.isdigit() for char in password):
                raise ValidationError("Password must contain at least one digit.")
            if not any(char.isalpha() for char in password):
                raise ValidationError("Password must contain at least one letter.")
            if not any(char in "!@#$%^&*()-_+=<>?" for char in password):
                raise ValidationError("Password must contain at least one special character.")

        return cleaned_data
    def save(self, commit=True):
        user = super().save(commit=False)
        user.password = make_password(self.cleaned_data['password'])  # Hashing the password
        if commit:
            user.save()
        return user

class LoginForm(forms.Form):
    email = forms.EmailField(
        error_messages={'required': 'The Email field is required'},
        widget=forms.TextInput(attrs={'autofocus': True}),
        label='Email Address'
    )
    password = forms.CharField(
        error_messages={'required': 'The Password field is required'},
        label='Password',
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
    )
    remember = forms.BooleanField(required=False, widget=forms.CheckboxInput())
    def clean_email(self):
        email = self.cleaned_data.get('email')
        try:
            user = User.objects.get(email=email)
        except:
            raise forms.ValidationError(email_exist)
        return email
    
class ForgotPasswordForm(forms.Form):
    email = forms.EmailField(
        error_messages={'required': 'The Email field is required'},
        widget=forms.TextInput(attrs={'autofocus': True}),
        label='Email Address'
    )
    def clean_email(self):
        email = self.cleaned_data.get('email')
        try:
            user = User.objects.get(email=email)
        except:
            raise forms.ValidationError(email_exist)
        return email
    
class OTPVerificationForm(forms.Form):
    email = forms.EmailField(
        error_messages={'required': 'The Email field is required'},
        widget=forms.TextInput(attrs={'autofocus': True}),
        label='Email Address'
    )
    otp = forms.CharField(error_messages={'required': 'The OTP field is required'},max_length=6, min_length=6, widget=forms.TextInput(attrs={'autocomplete': 'off'}))



class ResetPasswordForm(forms.Form):
    email = forms.EmailField()
    new_password = forms.CharField(error_messages={'required': 'The new password field is required'},widget=forms.PasswordInput())
    confirm_password = forms.CharField(error_messages={'required': 'The confirm password field is required'},widget=forms.PasswordInput())

    def clean(self):
        cleaned_data = super().clean()
        new_password = self.cleaned_data.get('new_password')
        confirm_password = self.cleaned_data.get('confirm_password')
        
        # if new_password != confirm_password:
        #     raise forms.ValidationError(passwordnotmatch)

        if new_password and confirm_password:
            if new_password != confirm_password:
                self.add_error('new_password',passwordnotmatch)
                # raise forms.ValidationError(passwordnotmatch)
        if new_password:
            if len(new_password) < 8:
                raise ValidationError("Password must be at least 8 characters long.")
            if not any(char.isdigit() for char in new_password):
                raise ValidationError("Password must contain at least one digit.")
            if not any(char.isalpha() for char in new_password):
                raise ValidationError("Password must contain at least one letter.")
            if not any(char in "!@#$%^&*()-_+=<>?" for char in new_password):
                raise ValidationError("Password must contain at least one special character.")
        return cleaned_data


class ProductReviewForm(forms.ModelForm):
    class Meta:
        model = ProductReview
        fields = ['name', 'email', 'rating', 'comment']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'reviews__comment--reply__input', 'placeholder': 'Your Name....'}),
            'email': forms.EmailInput(attrs={'class': 'reviews__comment--reply__input', 'placeholder': 'Your Email....'}),
            'comment': forms.Textarea(attrs={'class': 'reviews__comment--reply__textarea', 'placeholder': 'Your Comments....'}),
            'rating': forms.HiddenInput()
        }

class ContactUsForm(forms.ModelForm):
    class Meta:
        model = ContactUs
        fields = ['first_name', 'last_name', 'phone', 'email', 'message']