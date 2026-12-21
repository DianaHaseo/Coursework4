
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from mailing.validators import validate_start_time_not_past


class Recipient(models.Model):
    """Получатель рассылки."""

    email = models.EmailField(
        unique=True,
        verbose_name="Электронная почта",
    )
    full_name = models.CharField(
        max_length=150,
        verbose_name="Ф.И.О.",
    )
    comment = models.TextField(
        blank=True,
        verbose_name="Комментарий",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recipients",
        verbose_name="Владелец",
    )

    def __str__(self):
        return f"{self.full_name} ({self.email})"

    class Meta:
        verbose_name = "Получатель"
        verbose_name_plural = "Получатели"
        ordering = ("full_name",)


class Message(models.Model):
    """Сообщение для рассылки."""

    subject = models.CharField(
        max_length=255,
        verbose_name="Тема письма",
    )
    body = models.TextField(
        verbose_name="Тело письма",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name="Владелец",
    )

    def __str__(self):
        return self.subject

    class Meta:
        verbose_name = "Сообщение"
        verbose_name_plural = "Сообщения"
        ordering = ("subject",)


class Mailing(models.Model):
    """Рассылка сообщений получателям."""

    STATUS_CREATED = "Создана"
    STATUS_STARTED = "Запущена"
    STATUS_FINISHED = "Завершена"

    STATUS_CHOICES = [
        (STATUS_CREATED, "Создана"),
        (STATUS_STARTED, "Запущена"),
        (STATUS_FINISHED, "Завершена"),
    ]

    start_time = models.DateTimeField(
        validators=[validate_start_time_not_past],
        verbose_name="Дата и время начала",
    )
    end_time = models.DateTimeField(
        verbose_name="Дата и время окончания",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_CREATED,
        verbose_name="Статус",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Активна",
    )
    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name="mailings",
        verbose_name="Сообщение",
    )
    recipients = models.ManyToManyField(
        Recipient,
        related_name="mailings",
        verbose_name="Получатели",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mailings",
        verbose_name="Владелец",
    )

    def clean(self):
        """Проверяет корректность дат рассылки."""
        super().clean()

        if (
            self.start_time
            and self.end_time
            and self.start_time >= self.end_time
        ):
            raise ValidationError({
                "end_time": (
                    "Дата и время окончания должны быть позже "
                    "даты и времени начала."
                )
            })

    def update_status(self):
        """Обновляет статус рассылки с учётом текущего времени."""
        current_time = timezone.now()

        if current_time < self.start_time:
            new_status = self.STATUS_CREATED
        elif current_time <= self.end_time:
            new_status = self.STATUS_STARTED
        else:
            new_status = self.STATUS_FINISHED

        if self.status != new_status:
            self.status = new_status
            self.save(update_fields=["status"])

        return self.status

    def __str__(self):
        return f"Рассылка №{self.pk} — {self.status}"

    class Meta:
        verbose_name = "Рассылка"
        verbose_name_plural = "Рассылки"
        ordering = ("-start_time",)


class MailingAttempt(models.Model):
    """Попытка отправки рассылки."""

    STATUS_SUCCESS = "Успешно"
    STATUS_FAILED = "Не успешно"

    STATUS_CHOICES = [
        (STATUS_SUCCESS, "Успешно"),
        (STATUS_FAILED, "Не успешно"),
    ]

    attempt_time = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата и время попытки",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        verbose_name="Статус попытки",
    )
    server_response = models.TextField(
        blank=True,
        verbose_name="Ответ почтового сервера",
    )
    mailing = models.ForeignKey(
        Mailing,
        on_delete=models.CASCADE,
        related_name="attempts",
        verbose_name="Рассылка",
    )

    def __str__(self):
        return (
            f"Попытка отправки рассылки №{self.mailing_id}: "
            f"{self.status}"
        )

    class Meta:
        verbose_name = "Попытка отправки"
        verbose_name_plural = "Попытки отправки"
        ordering = ("-attempt_time",)
