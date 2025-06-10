from django.shortcuts import render
from .models import Product
from django.contrib.auth.decorators import login_required
from .forms import ProductForm
from django.shortcuts import redirect
from django.forms import modelformset_factory
from django.contrib import messages

@login_required
def product_list(request):
    products = Product.objects.all()
    return render(request, 'inventory/product_list.html', {'products': products})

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