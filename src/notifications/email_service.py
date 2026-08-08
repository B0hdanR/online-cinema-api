import logging
from email.message import EmailMessage

import aiosmtplib
from jinja2 import Environment, FileSystemLoader

from src.core.config import settings
from src.security.exceptions import EmailSendError


class EmailService:
    """
    Service responsible for sending application emails.
    """

    def __init__(self) -> None:
        self._jinja_env = Environment(
            loader=FileSystemLoader(settings.EMAIL_TEMPLATE_DIR)
        )

    async def send_activation_email(
        self,
        to_email: str,
        activation_token: str,
    ) -> None:
        """
        Send an account activation email.
        """

        activation_link = (
            f"{settings.API_URL}"
            f"/users/activate?token={activation_token}"
        )

        template = self._jinja_env.get_template("activation.html")

        html_body = template.render(
            activation_link=activation_link,
            email=to_email,
        )

        message = EmailMessage()
        message["From"] = settings.EMAIL_FROM
        message["To"] = to_email
        message["Subject"] = "Activate your Cinema account"

        message.set_content(
            "Please open this email in an HTML-compatible email client "
            "to activate your account."
        )
        message.add_alternative(
            html_body,
            subtype="html",
        )

        try:
            await aiosmtplib.send(
                message,
                hostname=settings.EMAIL_HOST,
                port=settings.EMAIL_PORT,
                use_tls=settings.EMAIL_USE_TLS,
                username=settings.EMAIL_HOST_USER or None,
                password=settings.EMAIL_HOST_PASSWORD or None,
            )

        except aiosmtplib.SMTPException as exc:
            logging.exception(
                "Failed to send activation email to %s",
                to_email,
            )
            raise EmailSendError from exc
