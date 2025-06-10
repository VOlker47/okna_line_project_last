from django import forms
from .models import Product

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'type', 'characteristics', 'size', 'quantity']

class InventoryForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['quantity']