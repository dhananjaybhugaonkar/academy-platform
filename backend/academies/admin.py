from django.contrib import admin

from .models import Academy, Membership


class MembershipInline(admin.TabularInline):
    """Shows an academy's members on the academy's own page."""

    model = Membership
    extra = 0
    autocomplete_fields = ('user',)


@admin.register(Academy)
class AcademyAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'plan', 'time_zone', 'created_at')
    list_filter = ('plan',)
    search_fields = ('name',)
    readonly_fields = ('created_at',)
    inlines = [MembershipInline]


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'academy', 'role', 'status', 'created_at')
    list_filter = ('role', 'status', 'academy')
    search_fields = ('user__email', 'academy__name')
    autocomplete_fields = ('user', 'academy')
    list_select_related = ('user', 'academy')
    readonly_fields = ('created_at',)
