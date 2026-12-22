from django.urls import path

from .views import go_redirect

urlpatterns = [
    path("<int:pk>/", go_redirect, name="go"),
]
