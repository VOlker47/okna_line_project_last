from django import forms
from .models import Document, DocumentItem
from inventory.models import Product

class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ['doc_type']
        widgets = {'doc_type': forms.HiddenInput()}

class DocumentItemForm(forms.ModelForm):
    product_name = forms.CharField(label='Название товара', max_length=100)
    characteristics = forms.CharField(label='Характеристика', required=False)
    size = forms.CharField(label='Размер', required=False)
    quantity = forms.IntegerField(label='Количество')
    note = forms.CharField(label='Комментарий', required=False)

    class Meta:
        model = DocumentItem
        fields = ['product_name', 'characteristics', 'size', 'quantity', 'note']