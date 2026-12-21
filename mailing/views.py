from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.cache import cache
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_POST
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from mailing.forms import MailingForm, MessageForm, RecipientForm
from mailing.models import Mailing, MailingAttempt, Message, Recipient
from mailing.services import send_mailing


class OwnerQuerySetMixin:
    """Ограничивает доступ к объектам их владельцем."""

    def get_queryset(self):
        return super().get_queryset().filter(owner=self.request.user)


@method_decorator(
    cache_control(private=True, max_age=300),
    name="dispatch",
)
class HomeView(TemplateView):
    """Главная страница со сводной статистикой сервиса."""

    template_name = "home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        cache_key = "home_page_statistics"
        statistics = cache.get(cache_key)

        if statistics is None:
            now = timezone.now()

            for mailing in Mailing.objects.all():
                mailing.update_status()

            statistics = {
                "total_mailings": Mailing.objects.count(),
                "active_mailings": Mailing.objects.filter(
                    is_active=True,
                    start_time__lte=now,
                    end_time__gte=now,
                    status=Mailing.STATUS_STARTED,
                ).count(),
                "total_recipients": (
                    Recipient.objects.values("email").distinct().count()
                ),
            }

            cache.set(cache_key, statistics, 300)

        context.update(statistics)

        return context


# Получатели


class RecipientListView(LoginRequiredMixin, ListView):
    model = Recipient
    template_name = "mailing/recipient_list.html"
    context_object_name = "recipients"

    def get_queryset(self):
        if self.request.user.has_perm("mailing.view_recipient"):
            return Recipient.objects.all()

        return Recipient.objects.filter(owner=self.request.user)


class RecipientCreateView(LoginRequiredMixin, CreateView):
    model = Recipient
    form_class = RecipientForm
    template_name = "mailing/recipient_form.html"
    success_url = reverse_lazy("mailing:recipients")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class RecipientUpdateView(
    LoginRequiredMixin,
    OwnerQuerySetMixin,
    UpdateView,
):
    model = Recipient
    form_class = RecipientForm
    template_name = "mailing/recipient_form.html"
    success_url = reverse_lazy("mailing:recipients")


class RecipientDeleteView(
    LoginRequiredMixin,
    OwnerQuerySetMixin,
    DeleteView,
):
    model = Recipient
    template_name = "mailing/recipient_confirm_delete.html"
    success_url = reverse_lazy("mailing:recipients")


# Сообщения


class MessageListView(LoginRequiredMixin, ListView):
    model = Message
    template_name = "mailing/message_list.html"
    context_object_name = "messages"

    def get_queryset(self):
        return Message.objects.filter(owner=self.request.user)


class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = "mailing/message_form.html"
    success_url = reverse_lazy("mailing:messages")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MessageUpdateView(
    LoginRequiredMixin,
    OwnerQuerySetMixin,
    UpdateView,
):
    model = Message
    form_class = MessageForm
    template_name = "mailing/message_form.html"
    success_url = reverse_lazy("mailing:messages")


class MessageDeleteView(
    LoginRequiredMixin,
    OwnerQuerySetMixin,
    DeleteView,
):
    model = Message
    template_name = "mailing/message_confirm_delete.html"
    success_url = reverse_lazy("mailing:messages")


# Рассылки пользователя


class MailingListView(LoginRequiredMixin, ListView):
    model = Mailing
    template_name = "mailing/mailing_list.html"
    context_object_name = "mailings"

    def get_queryset(self):
        return (
            Mailing.objects
            .filter(owner=self.request.user)
            .select_related("message")
            .prefetch_related("recipients")
        )


class MailingCreateView(LoginRequiredMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = "mailing/mailing_form.html"
    success_url = reverse_lazy("mailing:mailings")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MailingUpdateView(
    LoginRequiredMixin,
    OwnerQuerySetMixin,
    UpdateView,
):
    model = Mailing
    form_class = MailingForm
    template_name = "mailing/mailing_form.html"
    success_url = reverse_lazy("mailing:mailings")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class MailingDeleteView(
    LoginRequiredMixin,
    OwnerQuerySetMixin,
    DeleteView,
):
    model = Mailing
    template_name = "mailing/mailing_confirm_delete.html"
    success_url = reverse_lazy("mailing:mailings")


class MailingDetailView(
    LoginRequiredMixin,
    OwnerQuerySetMixin,
    DetailView,
):
    model = Mailing
    template_name = "mailing/mailing_detail.html"
    context_object_name = "mailing"

    def get_object(self, queryset=None):
        mailing = super().get_object(queryset)
        mailing.update_status()
        return mailing


class MailingSendView(LoginRequiredMixin, View):
    """Ручной запуск отправки рассылки."""

    def post(self, request, pk):
        mailing = get_object_or_404(
            Mailing,
            pk=pk,
            owner=request.user,
        )

        try:
            attempts = send_mailing(mailing)

            messages.success(
                request,
                f"Обработка рассылки завершена. "
                f"Количество попыток: {len(attempts)}.",
            )

        except ValueError as error:
            messages.error(request, str(error))

        return redirect("mailing:mailing_detail", pk=pk)


# Личная статистика пользователя


class MailingStatisticsView(LoginRequiredMixin, TemplateView):
    """Показывает статистику рассылок текущего пользователя."""

    template_name = "mailing/statistics.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        attempts = MailingAttempt.objects.filter(
            mailing__owner=self.request.user
        )

        successful_attempts = attempts.filter(
            status=MailingAttempt.STATUS_SUCCESS
        ).count()

        failed_attempts = attempts.filter(
            status=MailingAttempt.STATUS_FAILED
        ).count()

        context["successful_attempts"] = successful_attempts
        context["failed_attempts"] = failed_attempts
        context["sent_messages"] = successful_attempts

        context["mailing_statistics"] = (
            Mailing.objects
            .filter(owner=self.request.user)
            .annotate(
                successful_attempts=Count(
                    "attempts",
                    filter=Q(
                        attempts__status=MailingAttempt.STATUS_SUCCESS
                    ),
                ),
                failed_attempts=Count(
                    "attempts",
                    filter=Q(
                        attempts__status=MailingAttempt.STATUS_FAILED
                    ),
                ),
            )
        )

        return context


# Управление всеми рассылками для менеджера


class ManagerMailingListView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    ListView,
):
    """Показывает менеджеру все рассылки сервиса."""

    model = Mailing
    template_name = "mailing/manager_mailings.html"
    context_object_name = "mailings"
    permission_required = "mailing.view_mailing"

    def get_queryset(self):
        return (
            Mailing.objects
            .select_related("owner", "message")
            .prefetch_related("recipients")
            .order_by("-id")
        )


@login_required
@permission_required("mailing.view_mailing", raise_exception=True)
@require_POST
def toggle_mailing_active(request, pk):
    """Включает или отключает рассылку менеджером."""

    mailing = get_object_or_404(Mailing, pk=pk)

    mailing.is_active = not mailing.is_active
    mailing.save(update_fields=["is_active"])

    cache.delete("home_page_statistics")

    if mailing.is_active:
        messages.success(
            request,
            f"Рассылка №{mailing.pk} включена.",
        )
    else:
        messages.success(
            request,
            f"Рассылка №{mailing.pk} отключена.",
        )

    return redirect("mailing:manager_mailings")
