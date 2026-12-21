from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from mailing.models import Mailing, Recipient


@receiver([post_save, post_delete], sender=Mailing)
def clear_cache_after_mailing_change(sender, instance, **kwargs):
    """Очищает кэш после изменения рассылки."""
    cache.delete("home_page_statistics")


@receiver([post_save, post_delete], sender=Recipient)
def clear_cache_after_recipient_change(sender, instance, **kwargs):
    """Очищает кэш после изменения получателя."""
    cache.delete("home_page_statistics")
