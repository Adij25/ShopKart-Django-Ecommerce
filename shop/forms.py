from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Order

User = get_user_model()


class CustomUserForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            "class": "form-control", "placeholder": "Enter email address",
            "autocomplete": "email",
        }),
    )

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")
        widgets = {
            "username": forms.TextInput(attrs={
                "class": "form-control", "placeholder": "Choose a username",
                "autocomplete": "username",
            }),
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ("password1", "password2"):
            self.fields[field_name].widget.attrs.update({
                "class": "form-control",
                "placeholder": "Enter password" if field_name == "password1"
                else "Confirm password",
            })


class LoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            "class": "form-control", "placeholder": "Username",
            "autocomplete": "username",
        }),
    )
    password = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control", "placeholder": "Password",
            "autocomplete": "current-password",
        }),
    )


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ("full_name", "phone", "address", "city", "postal_code", "notes")
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control", "autocomplete": "name"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "autocomplete": "tel", "inputmode": "tel"}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 3, "autocomplete": "street-address"}),
            "city": forms.TextInput(attrs={"class": "form-control", "autocomplete": "address-level2"}),
            "postal_code": forms.TextInput(attrs={"class": "form-control", "autocomplete": "postal-code", "inputmode": "numeric"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        digits = "".join(character for character in phone if character.isdigit())
        if not 7 <= len(digits) <= 15:
            raise forms.ValidationError("Enter a valid contact number.")
        return phone

    def clean_postal_code(self):
        value = self.cleaned_data["postal_code"].strip()
        if not 4 <= len(value) <= 12:
            raise forms.ValidationError("Enter a valid postal / PIN code.")
        return value
