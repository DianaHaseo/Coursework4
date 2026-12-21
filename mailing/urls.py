
from django.urls import path

from mailing.views import (
    ManagerMailingListView,
    MailingCreateView,
    MailingDeleteView,
    MailingDetailView,
    MailingListView,
    MailingSendView,
    MailingStatisticsView,
    MailingUpdateView,
    MessageCreateView,
    MessageDeleteView,
    MessageListView,
    MessageUpdateView,
    RecipientCreateView,
    RecipientDeleteView,
    RecipientListView,
    RecipientUpdateView,
    toggle_mailing_active,
)

app_name = "mailing"

urlpatterns = [
    # Получатели
    path("recipients/", RecipientListView.as_view(), name="recipients"),
    path("recipients/create/", RecipientCreateView.as_view(), name="recipient_create"),
    path("recipients/<int:pk>/update/", RecipientUpdateView.as_view(), name="recipient_update"),
    path("recipients/<int:pk>/delete/", RecipientDeleteView.as_view(), name="recipient_delete"),

    # Сообщения
    path("messages/", MessageListView.as_view(), name="messages"),
    path("messages/create/", MessageCreateView.as_view(), name="message_create"),
    path("messages/<int:pk>/update/", MessageUpdateView.as_view(), name="message_update"),
    path("messages/<int:pk>/delete/", MessageDeleteView.as_view(), name="message_delete"),

    # Управление рассылками менеджером
    path(
        "manager/mailings/",
        ManagerMailingListView.as_view(),
        name="manager_mailings",
    ),
    path(
        "manager/mailings/<int:pk>/toggle-active/",
        toggle_mailing_active,
        name="toggle_mailing_active",
    ),

    # Рассылки пользователя
    path("", MailingListView.as_view(), name="mailings"),
    path("create/", MailingCreateView.as_view(), name="mailing_create"),
    path("<int:pk>/", MailingDetailView.as_view(), name="mailing_detail"),
    path("<int:pk>/update/", MailingUpdateView.as_view(), name="mailing_update"),
    path("<int:pk>/delete/", MailingDeleteView.as_view(), name="mailing_delete"),
    path("<int:pk>/send/", MailingSendView.as_view(), name="mailing_send"),

    # Статистика
    path("statistics/", MailingStatisticsView.as_view(), name="statistics"),
]
