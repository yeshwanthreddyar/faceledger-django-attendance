from django.contrib import admin
from project_audit.dashboard import dashboard as audit_dashboard
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from desk import views

urlpatterns = [
    path("admin/logs/", audit_dashboard, name="project-audit-dashboard"),
    path("admin/", admin.site.urls),
    path("", views.dashboard, name="dashboard"),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("register/", views.register, name="register"),
    path("enroll/", views.enroll, name="enroll"),
    path("check-in/face/", views.face_checkin, name="face_checkin"),
    path("check-in/manual/", views.manual_checkin, name="manual_checkin"),
    path("face/revoke/", views.revoke, name="revoke"),
]
