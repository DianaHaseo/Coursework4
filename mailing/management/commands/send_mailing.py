
from django.core.management.base import BaseCommand, CommandError

from mailing.models import Mailing
from mailing.services import send_mailing


class Command(BaseCommand):
    help = "Запускает отправку выбранной рассылки."

    def add_arguments(self, parser):
        parser.add_argument(
            "mailing_id",
            type=int,
            help="ID рассылки, которую необходимо отправить.",
        )

    def handle(self, *args, **options):
        mailing_id = options["mailing_id"]

        try:
            mailing = Mailing.objects.get(pk=mailing_id)
        except Mailing.DoesNotExist:
            raise CommandError(
                f"Рассылка с ID {mailing_id} не найдена."
            )

        try:
            attempts = send_mailing(mailing)
        except ValueError as error:
            raise CommandError(str(error))

        self.stdout.write(
            self.style.SUCCESS(
                f"Рассылка №{mailing_id} обработана. "
                f"Количество попыток отправки: {len(attempts)}."
            )
        )
