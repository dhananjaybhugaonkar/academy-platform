from django.contrib import admin

from .models import DemoRequest


@admin.register(DemoRequest)
class DemoRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'academy', 'status', 'created_at')
    list_filter = ('status', 'academy')
    raw_id_fields = ('coach',)
    readonly_fields = ('created_at',)
