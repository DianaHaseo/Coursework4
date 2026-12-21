from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from users.views import (
    UserLoginView,
    UserLogoutView,
    UserRegisterView,
    activate_user,
    manager_users,
    toggle_user_active,
    verification_sent,
)

app_name = "users"

urlpatterns = [
    path("register/", UserRegisterView.as_view(), name="register"),
    path("login/", UserLoginView.as_view(), name="login"),
    path("logout/", UserLogoutView.as_view(), name="logout"),

    path(
        "verification-sent/",
        verification_sent,
        name="verification_sent",
    ),
    path(
        "activate/<uidb64>/<token>/",
        activate_user,
        name="activate",
    ),

    # Восстановление пароля
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="users/password_reset.html",
            email_template_name="users/password_reset_email.html",
            subject_template_name="users/password_reset_subject.txt",
            success_url=reverse_lazy("users:password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="users/password_reset_done.html",
        ),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="users/password_reset_confirm.html",
            success_url=reverse_lazy("users:password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="users/password_reset_complete.html",
        ),
        name="password_reset_complete",
    ),

    # Панель менеджера
    path(
        "manager/users/",
        manager_users,
        name="manager_users",
    ),
    path(
        "manager/users/<int:pk>/toggle-active/",
        toggle_user_active,
        name="toggle_user_active",
    ),
]
