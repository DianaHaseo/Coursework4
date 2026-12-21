from django.core.exceptions import ValidationError
from django.utils import timezone


def validate_start_time_not_past(value):
    """Проверяет, что дата начала рассылки не находится в прошлом."""
    if value < timezone.now():
        raise ValidationError(
            "Дата и время начала рассылки не могут быть в прошлом."
        )

