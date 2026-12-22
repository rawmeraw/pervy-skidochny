from django.contrib import admin

from .models import Promo, Store


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ["name", "bucket", "category", "source", "external_id"]
    list_filter = ["bucket", "source"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(Promo)
class PromoAdmin(admin.ModelAdmin):
    list_display = ["title", "store", "code", "discount_label", "date_end", "is_active", "source", "audience", "reusable", "clicks", "copies"]
    list_filter = ["is_active", "source", "store__bucket", "audience", "reusable"]
    search_fields = ["title", "code", "store__name"]
    actions = ["deactivate"]

    def deactivate(self, request, queryset):
        queryset.update(is_active=False)
    deactivate.short_description = "Отключить выбранное"
