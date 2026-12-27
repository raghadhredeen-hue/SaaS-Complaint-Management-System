"""`EmailSender`: the only interface for sending an email (FR-22, FR-27).

`SmtpEmailSender` sends through the configured SMTP server. Only the outbox
relay (`EmailNotificationDeliveryRelay`) sends emails; a failure raises, and
the relay records it and retries later.
"""

from typing import Protocol


class EmailSender(Protocol):
    def send_email(self, recipient_address: str, subject: str, html_body: str) -> None: ...
