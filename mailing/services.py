from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from mailing.models import MailingAttempt


def send_mailing(mailing):
    """
    Отправляет письма всем получателям рассылки
    и сохраняет результаты попыток отправки.
    """

    if not mailing.is_active:
        raise ValueError("Эта рассылка отключена менеджером.")

    now = timezone.now()

    if not mailing.start_time <= now <= mailing.end_time:
        raise ValueError(
            "Отправка рассылки возможна только "
            "в установленный временной интервал."
        )

    attempts = []
    recipients = mailing.recipients.all()

    for recipient in recipients:
        try:
            result = send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient.email],
                fail_silently=False,
            )

            if result:
                attempts.append(
                    MailingAttempt(
                        mailing=mailing,
                        status=MailingAttempt.STATUS_SUCCESS,
                        server_response="Письмо успешно отправлено.",
                    )
                )
            else:
                attempts.append(
                    MailingAttempt(
                        mailing=mailing,
                        status=MailingAttempt.STATUS_FAILED,
                        server_response=(
                            "Почтовый сервер не подтвердил отправку."
                        ),
                    )
                )

        except Exception as error:
            attempts.append(
                MailingAttempt(
                    mailing=mailing,
                    status=MailingAttempt.STATUS_FAILED,
                    server_response=str(error),
                )
            )

    if attempts:
        MailingAttempt.objects.bulk_create(attempts)

    mailing.update_status()

    return attempts
