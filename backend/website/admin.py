from django.contrib import admin

from .models import ContactMessage, Item, WebsiteContent


@admin.register(WebsiteContent)
class WebsiteContentAdmin(admin.ModelAdmin):
    list_display = ('academy', 'updated_at')
    # Photos are changed in the website editor, which also cleans them.
    readonly_fields = ('logo', 'home_photo', 'owner_photo', 'updated_at')


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'kind', 'academy', 'is_shown', 'has_permission')
    list_filter = ('kind', 'academy')
    readonly_fields = ('photo', 'created_at')


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('academy', 'is_answered', 'created_at')
    list_filter = ('academy',)
