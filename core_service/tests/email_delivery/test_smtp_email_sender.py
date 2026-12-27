"""`SmtpEmailSender` asks the server what it offers only after greeting it (EHLO), as SMTP requires.

The server lists STARTTLS and AUTH only in its answer to EHLO. Asking before the greeting finds an
empty list, so the email went out unencrypted, and the password in clear, even to a server that
offers STARTTLS. The fake below keeps smtplib's own `has_extn` and replaces only the network.
"""

import smtplib

import pytest

from core_service.email_delivery.smtp_email_sender import SmtpEmailSender


class FakeSmtpServerSession(smtplib.SMTP):
    """smtplib's client with the network replaced: EHLO fills the offered extensions as a real answer would."""

    offered_extensions: dict[str, str] = {}
    sessions: list["FakeSmtpServerSession"] = []

    def __init__(self, host: str, port: int, timeout: float) -> None:
        super().__init__()  # no host: smtplib does not connect
        self.steps: list[str] = []
        self.encrypted = False
        FakeSmtpServerSession.sessions.append(self)

    def ehlo(self, name: str = "") -> tuple[int, bytes]:
        self.steps.append("ehlo")
        self.does_esmtp = True
        self.esmtp_features = dict(self.offered_extensions)
        return 250, b"ok"

    def starttls(self, *args, **kwargs) -> tuple[int, bytes]:
        self.steps.append("starttls")
        self.encrypted = True
        self.esmtp_features = {}  # after STARTTLS the client must greet again (RFC 3207)
        return 220, b"ready"

    def login(self, user: str, password: str, *, initial_response_ok: bool = True) -> tuple[int, bytes]:
        self.steps.append(f"login{'' if self.encrypted else ' in clear'}")
        return 235, b"ok"

    def send_message(self, message, *args, **kwargs) -> dict:
        self.steps.append(f"send{'' if self.encrypted else ' in clear'}")
        return {}

    def quit(self) -> tuple[int, bytes]:
        return 221, b"bye"


@pytest.fixture
def smtp_server(monkeypatch):
    FakeSmtpServerSession.sessions = []
    monkeypatch.setattr(smtplib, "SMTP", FakeSmtpServerSession)
    return FakeSmtpServerSession


def test_a_server_offering_starttls_gets_the_email_and_the_password_encrypted(smtp_server) -> None:
    smtp_server.offered_extensions = {"starttls": "", "auth": "PLAIN LOGIN"}

    SmtpEmailSender("smtp.example", 587, "no-reply@example.test", "relay-user", "relay-password").send_email(
        "sara@example.test", "Subject", "<p>Body</p>"
    )

    [session] = smtp_server.sessions
    assert session.steps == ["ehlo", "starttls", "ehlo", "login", "send"]


def test_a_server_without_starttls_still_gets_the_email(smtp_server) -> None:
    """A local mail server for development (Mailpit) offers no STARTTLS: the email goes as before."""
    smtp_server.offered_extensions = {}

    SmtpEmailSender("localhost", 1025, "no-reply@example.test").send_email("sara@example.test", "Subject", "<p>Body</p>")

    [session] = smtp_server.sessions
    assert session.steps == ["ehlo", "send in clear"]
