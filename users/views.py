
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
)
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import LoginView, LogoutView
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.http import require_POST
from django.views.generic import CreateView

from users.forms import UserLoginForm, UserRegisterForm
from users.models import User


class UserRegisterView(CreateView):
    """Регистрация пользователя с подтверждением электронной почты."""

    form_class = UserRegisterForm
    template_name = "users/register.html"
    success_url = reverse_lazy("users:verification_sent")

    def form_valid(self, form):
        user = form.save(commit=False)
        user.is_active = False
        user.save()

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)

        activation_url = self.request.build_absolute_uri(
            reverse(
                "users:activate",
                kwargs={"uidb64": uid, "token": token},
            )
        )

        send_mail(
            subject="Подтверждение регистрации",
            message=(
                f"Здравствуйте!\n\n"
                f"Для подтверждения электронной почты перейдите по ссылке:\n"
                f"{activation_url}\n\n"
                f"Если вы не регистрировались, проигнорируйте это письмо."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
        )

        return redirect(self.success_url)


class UserLoginView(LoginView):
    """Авторизация пользователя."""

    form_class = UserLoginForm
    template_name = "users/login.html"
    redirect_authenticated_user = True


class UserLogoutView(LogoutView):
    """Выход пользователя из аккаунта."""

    next_page = reverse_lazy("users:login")


def verification_sent(request):
    """Страница с сообщением об отправке письма."""

    return render(request, "users/verification_sent.html")


def activate_user(request, uidb64, token):
    """Подтверждает электронную почту и активирует аккаунт."""

    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if (
        user is not None
        and not user.is_active
        and default_token_generator.check_token(user, token)
    ):
        user.is_active = True
        user.save(update_fields=["is_active"])
        messages.success(
            request,
            "Электронная почта подтверждена. Теперь вы можете войти.",
        )
        return redirect("users:login")

    return render(request, "users/activation_invalid.html")


@login_required
@permission_required("users.view_user", raise_exception=True)
def manager_users(request):
    """Показывает менеджеру список пользователей."""

    users = User.objects.all().order_by("email")

    return render(
        request,
        "users/manager_users.html",
        {"users": users},
    )


@login_required
@permission_required("users.view_user", raise_exception=True)
@require_POST
def toggle_user_active(request, pk):
    """Блокирует или разблокирует пользователя."""

    user = get_object_or_404(User, pk=pk)

    if user.pk == request.user.pk:
        messages.error(
            request,
            "Нельзя заблокировать или разблокировать собственный аккаунт.",
        )
        return redirect("users:manager_users")

    if user.is_superuser or user.is_staff:
        messages.error(
            request,
            "Менеджер не может изменять статус администратора.",
        )
        return redirect("users:manager_users")

    user.is_active = not user.is_active
    user.save(update_fields=["is_active"])

    if user.is_active:
        messages.success(
            request,
            f"Пользователь {user.email} разблокирован.",
        )
    else:
        messages.success(
            request,
            f"Пользователь {user.email} заблокирован.",
        )

    return redirect("users:manager_users")
