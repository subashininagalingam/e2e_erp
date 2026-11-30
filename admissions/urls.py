from django.urls import path

from . import views

app_name = "admissions"
urlpatterns = [
    path("", views.admission_list, name="list"),
    path("new/", views.admission_create, name="create"),
    path("manager/", views.manager_queue, name="manager_queue"),
    path("founder/", views.founder_center, name="founder_center"),
    path("courses/", views.course_list, name="course_list"),
    path("courses/new/", views.course_form, name="course_create"),
    path("courses/<int:pk>/", views.course_form, name="course_edit"),
    path("export/<str:fmt>/", views.admission_export, name="export"),
    path("<int:pk>/", views.admission_detail, name="detail"),
    path("<int:pk>/edit/", views.admission_edit, name="edit"),
    path("<int:pk>/decide/", views.admission_decide, name="decide"),
    path("<int:pk>/cancel/", views.admission_cancel, name="cancel"),
]
