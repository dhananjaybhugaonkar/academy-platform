from django.urls import path

from . import views

app_name = 'families'

urlpatterns = [
    path('', views.family_list, name='list'),
    path('new/', views.family_new, name='new'),
    path('<int:pk>/', views.family_detail, name='detail'),
    path('<int:pk>/approve/', views.family_approve, name='approve'),
    path('<int:pk>/pause/', views.family_pause, name='pause'),
    path('<int:family_pk>/children/new/', views.student_edit, name='student_new'),
    path('<int:family_pk>/children/<int:pk>/', views.student_edit, name='student'),
]
