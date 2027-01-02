from django.urls import path

from . import public, views

app_name = 'website'

EDITOR = 'academies/<int:academy_pk>/website/'

urlpatterns = [
    # For everyone
    path('', public.home, name='home'),
    path('academy/<slug:slug>/', public.academy_home, name='academy_home'),
    path('contact/<slug:slug>/', public.contact, name='contact'),
    path('contact/<slug:slug>/thanks/', public.contact_thanks, name='contact_thanks'),
    path('photos/<slug:slug>/', public.photos, name='photos'),
    path('shop/<slug:slug>/', public.shop, name='shop'),
    # For the owner and admins
    path(EDITOR, views.start, name='editor'),
    path(f'{EDITOR}starter-texts/', views.starter_texts, name='starter_texts'),
    path(f'{EDITOR}photos/add/', views.photos_add, name='photos_add'),
    path(f'{EDITOR}list/<slug:kind>/', views.item_list, name='items'),
    path(f'{EDITOR}list/<slug:kind>/new/', views.item_edit, name='item_new'),
    path(f'{EDITOR}list/<slug:kind>/<int:pk>/', views.item_edit, name='item'),
    path(f'{EDITOR}list/<slug:kind>/<int:pk>/move/', views.item_move, name='item_move'),
    path(f'{EDITOR}list/<slug:kind>/<int:pk>/delete/', views.item_delete, name='item_delete'),
    path(f'{EDITOR}<slug:part>/', views.form_page, name='form'),
    path('academies/<int:academy_pk>/messages/', views.message_list, name='messages'),
    path('academies/<int:academy_pk>/messages/<int:pk>/', views.message_change, name='message'),
]
