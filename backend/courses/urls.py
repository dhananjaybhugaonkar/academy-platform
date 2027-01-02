from django.urls import path

from . import views

app_name = 'courses'

urlpatterns = [
    path('courses/<slug:slug>/', views.public_list, name='public_list'),
    path('courses/<slug:slug>/<slug:course_slug>/', views.public_detail, name='public_detail'),
    path('academies/<int:academy_pk>/courses/', views.course_list, name='list'),
    path('academies/<int:academy_pk>/courses/new/', views.course_edit, name='new'),
    path('academies/<int:academy_pk>/courses/<int:pk>/', views.course_edit, name='edit'),
]
