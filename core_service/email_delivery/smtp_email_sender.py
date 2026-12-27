"""`SmtpEmailSender`: sends HTML emails through an SMTP server (STARTTLS when the server offers it).

The server lists what it offers (STARTTLS, AUTH...) only in its answer to EHLO, so the sender greets it
first, then asks. After STARTTLS the session starts again, so it greets once more before logging in.
"""

import smtplib
from email.message import EmailMessage


class SmtpEmailSender:
    def __init__(self, host: str, port: int, sender_address: str, username: str | None = None, password: str | None = None) -> None:
        self._host = host
        self._port = port
        self._sender_address = sender_address
        self._username = username
        self._password = password

    def send_email(self, recipient_address: str, subject: str, html_body: str) -> None:
        message = EmailMessage()
        message["From"] = self._sender_address
        message["To"] = recipient_address
        message["Subject"] = subject
        message.set_content(html_body, subtype="html")
        with smtplib.SMTP(self._host, self._port, timeout=10) as smtp:
            smtp.ehlo()
            if smtp.has_extn("starttls"):
                smtp.starttls()
                smtp.ehlo()
            if self._username:
                smtp.login(self._username, self._password or "")
            smtp.send_message(message)
