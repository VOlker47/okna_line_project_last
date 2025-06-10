from django.db import models

class Product(models.Model):
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=50)
    characteristics = models.TextField(blank=True)
    size = models.CharField(max_length=50)
    quantity = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.name} ({self.size}) — {self.quantity} шт."