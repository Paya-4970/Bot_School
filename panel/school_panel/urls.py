from django.urls import path
from . import views

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("student/<int:student_id>/", views.student_detail, name="student_detail"),
]
from . import views as v
urlpatterns += [
    path("study-logs/<int:student_id>/<str:date_str>/approve/", v.approve_study_log, name="approve_study_log"),
    path("study-logs/", v.study_log_list, name="study_log_list"),
    path("study-logs/<int:student_id>/<str:date_str>/", v.study_log_detail, name="study_log_detail"),
]