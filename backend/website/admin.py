from django.contrib import admin

from .models import WebsiteContent


@admin.register(WebsiteContent)
class WebsiteContentAdmin(admin.ModelAdmin):
    list_display = ('academy', 'updated_at')
    # Photos are changed in the website editor, which also cleans them.
    readonly_fields = ('home_photo', 'owner_photo', 'updated_at')
