from django.urls import path

from . import views

app_name = 'demos'

urlpatterns = [
    path('free-demo/<slug:slug>/', views.book, name='book'),
    path('free-demo/<slug:slug>/thanks/', views.thanks, name='thanks'),
    path('academies/<int:academy_pk>/demos/', views.request_list, name='list'),
    path('academies/<int:academy_pk>/demos/<int:pk>/', views.request_detail, name='detail'),
]
