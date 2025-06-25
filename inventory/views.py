from django.shortcuts import render, redirect, get_object_or_404
from .models import Product
from django.contrib.auth.decorators import login_required
from .forms import ProductForm, InventoryForm
from django.forms import modelformset_factory
from django.contrib import messages
from django.db.models import Q
from django.db.models.functions import Lower

@login_required
def product_list(request):
    q = request.GET.get('q', '').strip()
    q_lower = q.strip().lower()
    products = Product.objects.all()
    if q:
        # Преобразуем к списку, фильтруем в Python
        products = [
            p for p in products 
            if q_lower in (p.name or '').lower()
            or q_lower in (p.characteristics or '').lower()
            or q_lower in (p.size or '').lower()
        ]
    return render(request, 'inventory/product_list.html', {'products': products, 'q': q})

@login_required
def product_add(request):
    if request.user.userprofile.role != 'worker':
        return redirect('product_list')

    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('product_list')
    else:
        form = ProductForm()
    return render(request, 'inventory/product_add.html', {'form': form})

@login_required
def inventory_update(request):
    if request.user.userprofile.role != 'worker':
        return redirect('dashboard')
    
    ProductFormSet = modelformset_factory(Product, form=InventoryForm, extra=0)
    if request.method == 'POST':
        formset = ProductFormSet(request.POST)
        if formset.is_valid():
            formset.save()
            messages.success(request, 'Остатки успешно обновлены!')
            return redirect('product_list')
    else:
        formset = ProductFormSet(queryset=Product.objects.all())
    return render(request, 'inventory/inventory_update.html', {'formset': formset})

@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    # Только складской работник и директор могут удалять
    if request.user.userprofile.role not in ['worker', 'director']:
        messages.error(request, 'У вас нет прав удалить товар.')
        return redirect('product_list')

    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        if product.quantity == 0:
            product.delete()
            messages.success(request, 'Товар успешно удалён.')
        else:
            messages.error(request, 'Сначала установите количество равным нулю.')
        return redirect('product_list')

    # Если GET — спросить подтверждение (можно просто редиректить)
    return render(request, 'inventory/product_confirm_delete.html', {'product': product})

@login_required
def product_decrement(request, pk):
    if request.method == 'POST':
        # получаем введённое число
        try:
            qty = int(request.POST.get('decrement_qty', 0))
        except ValueError:
            qty = 0
        product = get_object_or_404(Product, pk=pk)
        if 1 <= qty <= product.quantity:
            product.quantity -= qty
            product.save()
            messages.success(request, f'Из «{product.name}» списано {qty} шт.')
        else:
            messages.error(request, 'Неверное количество для списания.')
    return redirect('product_list')