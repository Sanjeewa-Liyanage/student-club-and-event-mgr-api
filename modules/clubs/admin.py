from django.contrib import admin

from modules.clubs.models import Announcement, Club, ClubCategory


@admin.register(ClubCategory)
class ClubCategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "description")
    search_fields = ("name",)


@admin.register(Club)
class ClubAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "category", "coordinator", "status", "established_date")
    list_filter = ("status", "category")
    search_fields = ("name",)


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "club", "published_by", "created_at")
    list_filter = ("club",)
    search_fields = ("title", "content")
