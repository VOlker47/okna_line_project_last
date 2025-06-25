import yadisk
import io
from .forms import DocumentForm, DocumentItemForm
from .models import Document, DocumentItem
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.forms import modelformset_factory
from django.core.files.base import ContentFile
from django.http import HttpResponseRedirect
from django.contrib import messages
from django.db.models import Q
from inventory.models import Product
from docx import Document as DocxDocument
from docx.shared import Pt
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from io import BytesIO

DOC_TYPE_DISPLAY = {
    'arrival': 'Поступление',
    'writeoff': 'Списание',
    'inventory': 'Инвентаризация',
    'issue': 'Выдача'
}

@login_required
def document_create(request, doc_type):
    allowed_roles = {
        'arrival': ['worker'],
        'writeoff': ['worker'],
        'issue': ['manager'],
        'inventory': ['worker'],
    }
    if request.user.userprofile.role not in allowed_roles.get(doc_type, []):
        return redirect('dashboard')

    DocumentItemFormSet = modelformset_factory(DocumentItem, form=DocumentItemForm, extra=1, can_delete=False)

    if request.method == 'POST' and 'save_to_db' in request.POST:
        doc_form = DocumentForm(request.POST)
        formset = DocumentItemFormSet(request.POST, queryset=DocumentItem.objects.none())
        if doc_form.is_valid() and formset.is_valid():
            document = doc_form.save(commit=False)
            document.doc_type = doc_type
            document.created_by = request.user
            document.save()
            create_position = 0
            for form in formset:
                if form.cleaned_data and form.cleaned_data.get('product_name') and form.cleaned_data.get('quantity'):
                    product_name = form.cleaned_data['product_name']
                    characteristics = form.cleaned_data.get('characteristics', '')
                    size = form.cleaned_data.get('size', '')
                    quantity = form.cleaned_data['quantity']
                    note = form.cleaned_data.get('note', '')
                    product, created = Product.objects.get_or_create(
                        name=product_name,
                        size=size,
                        characteristics=characteristics,
                        defaults={'quantity': 0}
                    )
                    if not created:
                        product.characteristics = characteristics
                        product.size = size
                        product.save()
                    
                    if doc_type in ['writeoff', 'issue']:
                        if product.quantity < quantity:
                            form.add_error('quantity', f'Недостаточно товара "{product.name}" на складе (доступно: {product.quantity})')
                            # Показываем форму с ошибкой и сразу возвращаемся!
                            return render(request, 'documents/document_create.html', {
                                'doc_form': doc_form,
                                'formset': formset,
                                'doc_type': doc_type,
                            })

                    item = form.save(commit=False)
                    item.product = product
                    item.document = document
                    item.quantity = quantity
                    item.characteristics = characteristics
                    item.size = size
                    item.note = note
                    item.save()
                    if doc_type == 'arrival':
                        product.quantity += quantity
                    elif doc_type in ['writeoff', 'issue']:
                        product.quantity -= quantity
                    product.save()
                    create_position += 1
            if create_position == 0:
                document.delete()
                print("Удален пустой документ!")
            else:
                generate_docx(document)
            doc_form = DocumentForm(initial={'doc_type': doc_type})
            formset = DocumentItemFormSet(queryset=DocumentItem.objects.none())
            return render(request, 'documents/document_create.html', {
                'doc_form': doc_form,
                'formset': formset,
                'doc_type': doc_type,
                'success': True,
            })
        else:
            # Форма невалидна, отрисовываем с ошибками
            return render(request, 'documents/document_create.html', {
                'doc_form': doc_form,
                'formset': formset,
                'doc_type': doc_type,
                'success': True,
            })

    # 2) Если POST (любой, кроме save_to_db) — этап подтверждения
    elif request.method == 'POST':
        doc_form = DocumentForm(request.POST)
        formset = DocumentItemFormSet(request.POST, queryset=DocumentItem.objects.none())
        if doc_form.is_valid() and formset.is_valid():
            # Сохраняем данные во временную сессию (или для confirm)
            request.session['doc_form_data'] = request.POST
            return render(request, 'documents/document_confirm.html', {
                'doc_form': doc_form,
                'formset': formset,
                'doc_type': doc_type,
            })
        else:
            # Форма невалидна — показываем с ошибками
            return render(request, 'documents/document_create.html', {
                'doc_form': doc_form,
                'formset': formset,
                'doc_type': doc_type,
            })

    doc_form = DocumentForm(initial={'doc_type': doc_type})
    formset = DocumentItemFormSet(queryset=DocumentItem.objects.none())
    return render(request, 'documents/document_create.html', {
        'doc_form': doc_form,
        'formset': formset,
        'doc_type': doc_type,
    })
    
@login_required
def document_list(request):
    q = request.GET.get('q', '').strip().lower()
    # Директор видит все документы, остальные — свои
    if request.user.userprofile.role == 'director':
        documents = Document.objects.all()
    else:
        documents = Document.objects.filter(created_by=request.user)

    doc_type_key = None
    for k, v in DOC_TYPE_DISPLAY.items():
        if q in v.lower():
            doc_type_key = k
            break

    if q:
        filter_query = Q(created_at__icontains=q)
        if doc_type_key:
            filter_query = filter_query | Q(doc_type=doc_type_key)
        documents = documents.filter(filter_query)

    return render(request, 'documents/document_list.html', {'documents': documents, 'q': q})

@login_required
def document_delete(request, pk):
    # Только директор (или нужная роль) может удалять
    if request.user.userprofile.role != 'director':
        messages.error(request, 'Удалять документы может только директор.')
        return redirect('document_list')

    document = get_object_or_404(Document, pk=pk)
    if request.method == 'POST':
        document.delete()
        messages.success(request, 'Документ удалён.')
        return redirect('document_list')

    # Если GET — можно сделать страницу подтверждения
    return redirect('document_list')

def generate_docx(document):
    docx = DocxDocument()
    table = docx.add_table(rows=2, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = 'Table Grid'
    # --- Первая строка (шапка) ---
    row0 = table.rows[0].cells
    row0[0].merge(row0[1])
    row0[0].text = f"Документ: {document.get_doc_type_display()}"
    row0[2].text = f"Дата: {document.created_at.strftime('%d.%m.%Y %H:%M')}"
    row0[3].text = f"Создал: {document.created_by.get_full_name() or document.created_by.username}"
    # --- Вторая строка (заголовки столбцов) ---
    row1 = table.rows[1].cells
    row1[0].text = 'Товар'
    row1[1].text = 'Характеристика'
    row1[2].text = 'Размер'
    row1[3].text = 'Количество'
    # Сделать всю первую строку тёмно-серой
    for cell in table.rows[0].cells:
        set_cell_background(cell, '808080')
    # --- Остальные строки — твои товары ---
    for item in document.items.all():
        row = table.add_row().cells
        row[0].text = item.product.name
        row[1].text = item.characteristics or ''
        row[2].text = item.size or ''
        row[3].text = str(item.quantity)
    for row in table.rows:
        for cell in row.cells:
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                p.style.font.size = Pt(10)
                p.style.font.name = 'Arial'
    # Сохраняем файл во временный буфер
    buffer = io.BytesIO()
    docx.save(buffer)
    buffer.seek(0)
    filename = f"document_{document.id}.docx"
    # --- Сохраняем файл в Django (в базу, поле file) ---
    document.file.save(filename, ContentFile(buffer.getvalue()))
    document.save()
    # --- Сохраняем файл на Яндекс.Диск ---
    upload_to_yandex_disk(filename, buffer)
    buffer.close()

def set_cell_background(cell, color_hex):
    """cell — ячейка docx, color_hex — шестнадцатеричный цвет без #"""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:fill'), color_hex)
    tcPr.append(shd)

def upload_to_yandex_disk(filename, file_content):
    # Авторизация
    y = yadisk.YaDisk(token="y0__xCa57njARijqjggo6XEvxPLph2Pwo5P9Tfq4CmnLUB1qiJk0w")
    print(y.check_token())
    if not y.check_token():
        print("Токен не работает!")
        return
    y.upload(file_content, f"/Документы/{filename}")