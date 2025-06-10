from django.urls import path
from . import views

urlpatterns = [
    path('create/<str:doc_type>/', views.document_create, name='document_create'),
    path('', views.document_list, name='document_list'),
]
