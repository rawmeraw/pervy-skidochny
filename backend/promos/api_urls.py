from django.urls import path

from . import views

urlpatterns = [
    path("promos/", views.promo_list, name="promo-list"),
    path("promos/<int:pk>/", views.promo_detail, name="promo-detail"),
    path("promos/<int:pk>/copy/", views.copy_promo, name="promo-copy"),
    path("stores/<slug:slug>/", views.store_detail, name="store-detail"),
    path("meta/", views.meta, name="meta"),
]
