from django.db import models
from django.contrib.auth.models import User
from inventory.models import Product

class Document(models.Model):
    DOC_TYPES = [
        ('arrival', 'Поступление'),
        ('writeoff', 'Списание'),
        ('inventory', 'Инвентаризация'),
        ('issue', 'Выдача'),
    ]

    doc_type = models.CharField(max_length=20, choices=DOC_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    file = models.FileField(upload_to='documents/', blank=True, null=True)

    def __str__(self):
        return f"{self.get_doc_type_display()} от {self.created_at.strftime('%d.%m.%Y')}"

class DocumentItem(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    characteristics = models.CharField(max_length=100, blank=True, null=True)
    size = models.CharField('Размер', max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.product.name} — {self.quantity}"