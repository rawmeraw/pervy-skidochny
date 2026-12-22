from django.contrib import admin

from .models import Promo, Store


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ["title", "name", "bucket", "category", "source", "external_id"]
    list_filter = ["bucket", "source"]
    search_fields = ["name", "title", "description"]
    prepopulated_fields = {"slug": ["name"]}
    readonly_fields = ["created_at", "updated_at"]
    fields = ["title", "name", "slug", "bucket", "category", "cat_alias", "cities",
              "website", "description", "source", "external_id", "created_at", "updated_at"]


@admin.register(Promo)
class PromoAdmin(admin.ModelAdmin):
    list_display = ["title", "store", "code", "discount_label", "date_end", "is_active", "source", "audience", "reusable", "clicks", "copies"]
    list_filter = ["is_active", "source", "store__bucket", "audience", "reusable"]
    search_fields = ["title", "code", "store__name", "store__title"]
    actions = ["deactivate"]

    def deactivate(self, request, queryset):
        queryset.update(is_active=False)
    deactivate.short_description = "Отключить выбранное"
