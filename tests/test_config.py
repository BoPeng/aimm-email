"""[email.gmail] in aimm's config."""

from __future__ import annotations

import sys

import pytest
from aimm_core.channels import email_section, supported_emails
from aimm_core.config import Config
from aimm_core.mail import EmailNotificationConfig

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

from aimm_email import GmailNotificationConfig
from tests.conftest import PASSWORD


def load(text: str) -> Config:
    """A config of these sections (no marketplace or item needed)."""
    return Config.from_dict(tomllib.loads(text), partial=True)


def test_gmail_is_an_email_provider_on_aimms_smtp() -> None:
    assert supported_emails["gmail"] is GmailNotificationConfig
    assert issubclass(GmailNotificationConfig, EmailNotificationConfig)
    assert type(email_section("gmail", {})) is GmailNotificationConfig
    assert type(email_section("work", {"type": "gmail"})) is GmailNotificationConfig
    # smtp_* options are aimm's smtp, never gmail's
    assert (
        type(email_section("mine", {"smtp_username": "me@gmail.com"})) is EmailNotificationConfig
    )


def test_gmail_has_gmails_server_and_the_app_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GMAIL_SMTP_PASSWORD", PASSWORD)
    section = email_section("gmail", {"smtp_username": "me@gmail.com"})
    assert isinstance(section, GmailNotificationConfig)
    assert section.server() == ("smtp.gmail.com", 587)
    assert section.smtp_password == PASSWORD
    # without the variable there is no password, and nothing is sent
    monkeypatch.delenv("GMAIL_SMTP_PASSWORD")
    assert GmailNotificationConfig(name="gmail", email=["me@gmail.com"]).smtp_password is None
    # the section's own values win
    own = GmailNotificationConfig(name="gmail", smtp_password="own", smtp_port=465)
    assert (own.smtp_password, own.smtp_port) == ("own", 465)


def test_a_gmail_section_sends_through_gmail(
    smtp: "object", monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GMAIL_SMTP_PASSWORD", PASSWORD)
    config = load(
        '[email.gmail]\nsmtp_username = "me@gmail.com"\n[user]\nemail = "me@gmail.com"\n'
    )
    ((channel,),) = [config.user.channels()]
    assert channel.name == "email.gmail"
    assert channel.config.send_message("Hello", "A message")  # type: ignore[attr-defined]
    ((connection,),) = [smtp.connections]  # type: ignore[attr-defined]
    assert (connection["host"], connection["port"]) == ("smtp.gmail.com", 587)
    assert connection["login"] == ("me@gmail.com", PASSWORD)


def test_the_guidance() -> None:
    assert "apppasswords" in GmailNotificationConfig.option_help()["smtp_password"]
    assert GmailNotificationConfig.starter_config().startswith("[email.gmail]\n")
    keys = [f["key"] for f in GmailNotificationConfig.form_schema()]
    assert keys == ["smtp_username", "smtp_password", "smtp_from", "smtp_server"]
