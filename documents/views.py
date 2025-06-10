from django.shortcuts import render, redirect
from .forms import DocumentForm, DocumentItemForm
from .models import Document, DocumentItem
from django.contrib.auth.decorators import login_required
from django.forms import modelformset_factory
from inventory.models import Product
from docx import Document as DocxDocument
from django.core.files.base import ContentFile
from django.http import HttpResponseRedirect
import io

@login_required
def document_create(request, doc_type):
    # Доступ разрешён только определённым ролям
    allowed_roles = {
        'arrival': ['worker'],
        'writeoff': ['worker'],
        'issue': ['manager'],
        'inventory': ['worker'],
    }
    if request.user.userprofile.role not in allowed_roles.get(doc_type, []):
        return redirect('dashboard')

    DocumentItemFormSet = modelformset_factory(DocumentItem, form=DocumentItemForm, extra=1, can_delete=False)

    # 1) Первый заход — обычная форма
    if request.method == 'POST' and 'confirm' not in request.POST:
        doc_form = DocumentForm(initial={'doc_type': doc_type})
        formset = DocumentItemFormSet(request.POST, queryset=DocumentItem.objects.none())
        if doc_form.is_valid() and formset.is_valid():
            # Сохраняем данные во временную сессию (или передаём во второй POST через скрытые поля)
            request.session['doc_form_data'] = request.POST
            # Показываем страницу подтверждения
            return render(request, 'documents/document_confirm.html', {
                'doc_form': doc_form,
                'formset': formset,
                'doc_type': doc_type,
            })
    # 2) Второй заход (POST с кнопкой подтверждения)
    if request.method == 'POST':
        doc_form = DocumentForm(initial={'doc_type': doc_type})
        formset = DocumentItemFormSet(request.POST, queryset=DocumentItem.objects.none())
        print("DOC_FORM ERRORS:", doc_form.errors)
        print("FORMSET ERRORS:", formset.errors)
        if doc_form.is_valid() and formset.is_valid():
            print("------ ДОШЛИ ДО СОЗДАНИЯ ДОКУМЕНТА ------")
            document = doc_form.save(commit=False)
            document.doc_type = doc_type
            document.created_by = request.user
            document.save()
            for form in formset:
                print("FORM CLEANED DATA:", form.cleaned_data)
                if form.cleaned_data and form.cleaned_data.get('product_name') and form.cleaned_data.get('quantity'):
                    product_name = form.cleaned_data['product_name']
                    quantity = form.cleaned_data['quantity']
                    note = form.cleaned_data.get('note', '')
                    product, created = Product.objects.get_or_create(
                        name=product_name,
                        defaults={'type': '', 'characteristics': '', 'size': '', 'quantity': 0}
                    )
                    item = form.save(commit=False)
                    item.product = product
                    item.document = document
                    item.save()
                    if doc_type == 'arrival':
                        product.quantity += quantity
                    elif doc_type in ['writeoff', 'issue']:
                        product.quantity -= quantity
                    product.save()
            return redirect('document_list')
    else:
        doc_form = DocumentForm(initial={'doc_type': doc_type})
        formset = DocumentItemFormSet(queryset=DocumentItem.objects.none())
    return render(request, 'documents/document_create.html', {
        'doc_form': doc_form,
        'formset': formset,
        'doc_type': doc_type,
    })

@login_required
def document_list(request):
    # Директор видит все документы, остальные — свои
    if request.user.userprofile.role == 'director':
        documents = Document.objects.all()
    else:
        documents = Document.objects.filter(created_by=request.user)
    return render(request, 'documents/document_list.html', {'documents': documents})

@login_required
def generate_docx(document):
    docx = DocxDocument()
    docx.add_heading(f"Документ: {document.get_doc_type_display()}", 0)
    docx.add_paragraph(f"Дата: {document.created_at.strftime('%d.%m.%Y %H:%M')}")
    docx.add_paragraph(f"Создал: {document.created_by.username}")

    table = docx.add_table(rows=1, cols=4)
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Товар'
    hdr_cells[1].text = 'Характеристики'
    hdr_cells[2].text = 'Количество'
    hdr_cells[3].text = 'Комментарий'

    for item in document.items.all():
        row_cells = table.add_row().cells
        row_cells[0].text = item.product.name
        row_cells[1].text = item.product.characteristics or ''
        row_cells[2].text = str(item.quantity)
        row_cells[3].text = item.note or ''

    # Сохраняем файл во временный буфер
    buffer = io.BytesIO()
    docx.save(buffer)
    buffer.seek(0)
    filename = f"document_{document.id}.docx"
    document.file.save(filename, ContentFile(buffer.read()))
    buffer.close()