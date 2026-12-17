from django.urls import path

from . import views

app_name = "tasks_api"

urlpatterns = [
    path("", views.api_task_list, name="list"),
    path("<int:pk>/", views.api_task_detail, name="detail"),
]
