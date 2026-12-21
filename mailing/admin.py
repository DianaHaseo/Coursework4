
from django.contrib import admin

from mailing.models import Mailing, MailingAttempt, Message, Recipient


@admin.register(Recipient)
class RecipientAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "full_name", "owner")
    list_filter = ("owner",)
    search_fields = ("email", "full_name")
    ordering = ("full_name",)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("id", "subject", "owner")
    list_filter = ("owner",)
    search_fields = ("subject", "body")
    ordering = ("subject",)


@admin.register(Mailing)
class MailingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "start_time",
        "end_time",
        "status",
        "is_active",
        "message",
        "owner",
    )
    list_filter = (
        "status",
        "is_active",
        "start_time",
        "end_time",
        "owner",
    )
    search_fields = ("message__subject", "owner__email")
    filter_horizontal = ("recipients",)
    ordering = ("-start_time",)

    list_editable = ("is_active",)


@admin.register(MailingAttempt)
class MailingAttemptAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "mailing",
        "attempt_time",
        "status",
        "server_response",
    )
    list_filter = ("status", "attempt_time")
    search_fields = ("mailing__message__subject", "server_response")
    ordering = ("-attempt_time",)
    readonly_fields = ("attempt_time",)
