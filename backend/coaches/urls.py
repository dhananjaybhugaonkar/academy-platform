from django.urls import path

from . import views

app_name = 'coaches'

urlpatterns = [
    path('academies/<int:academy_pk>/coach/', views.me, name='me'),
    path('academies/<int:academy_pk>/coach/edit/', views.edit, name='edit'),
    path('academies/<int:academy_pk>/coaches/<int:pk>/', views.detail, name='detail'),
]
