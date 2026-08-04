from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect

admin.site.site_header  = "پنل مدیریت مدرسه"
admin.site.site_title   = "پنل مدرسه"
admin.site.index_title  = "مدیریت"

urlpatterns = [
    path("", lambda r: redirect("dashboard")),
    path("admin/", admin.site.urls),
    path("", include("school_panel.urls")),
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)