from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User

from .models import (
    Artist,
    AttendanceRecord,
    AuditLog,
    Guardian,
    Injury,
    PerformanceEvent,
    PerformanceStatistic,
    Team,
    TeamMembership,
    UserProfile,
)


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False


class UserAdmin(BaseUserAdmin):
    inlines = [UserProfileInline]


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ['name', 'season', 'is_active']
    search_fields = ['name']


@admin.register(Artist)
class ArtistAdmin(admin.ModelAdmin):
    list_display = ['display_name', 'date_of_birth', 'status', 'created_at']
    list_filter = ['status']
    search_fields = ['legal_first_name', 'legal_last_name', 'preferred_name']


@admin.register(AttendanceRecord)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['artist', 'team', 'session_date', 'status']
    list_filter = ['status', 'session_date']


@admin.register(Injury)
class InjuryAdmin(admin.ModelAdmin):
    list_display = ['artist', 'injury_type', 'severity', 'reported_date', 'visibility']
    list_filter = ['severity', 'visibility']


@admin.register(PerformanceStatistic)
class PerformanceAdmin(admin.ModelAdmin):
    list_display = ['artist', 'metric_name', 'metric_value', 'recorded_at']


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['action', 'resource_type', 'actor', 'created_at']
    list_filter = ['action', 'resource_type']
    readonly_fields = ['actor', 'action', 'resource_type', 'resource_id', 'details', 'ip_address', 'created_at']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
