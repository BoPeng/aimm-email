"""The configure chat's email tools: check the login and send a test, with SMTP faked."""

from __future__ import annotations

import smtplib
from pathlib import Path
from typing import Any, Dict, Type

import pytest
from aimm_core.mail import configure as cfg

from aimm_email import GmailNotificationConfig
from tests.conftest import PASSWORD, FakeSMTPServer

APP_PASSWORD = "abcd efgh ijkl mnop"
SECTION: Dict[str, Any] = {
    "smtp_server": "smtp.example.com",
    "smtp_username": "me@example.com",
    "smtp_password": PASSWORD,
    # from [user]
    "email": "me@example.com",
    "name": "me",
}


@pytest.fixture(autouse=True)
def no_password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)


def refuse_login(monkeypatch: pytest.MonkeyPatch, code: int, text: str) -> None:
    def login(self: Any, user: str, password: str) -> None:
        raise smtplib.SMTPAuthenticationError(code, f"{text} {password}".encode())

    monkeypatch.setattr(smtplib.SMTP, "login", login)
    monkeypatch.setattr(smtplib.SMTP_SSL, "login", login)


def tool(cls: Type[GmailNotificationConfig], provider: str, name: str) -> Any:
    return {t["name"]: t for t in cls.configure_tools(provider)}[name]


def test_gmail_says_when_it_wants_an_app_password(
    smtp: FakeSMTPServer, monkeypatch: pytest.MonkeyPatch
) -> None:
    gmail = {"smtp_username": "me@gmail.com", "email": "me@gmail.com"}
    with pytest.raises(ValueError, match="GMAIL_SMTP_PASSWORD"):
        cfg.check_login(GmailNotificationConfig, gmail)
    with pytest.raises(ValueError, match="Gmail address"):
        cfg.check_login(GmailNotificationConfig, {"smtp_password": APP_PASSWORD})

    monkeypatch.setenv("GMAIL_SMTP_PASSWORD", "my-google-password")
    result = cfg.check_login(GmailNotificationConfig, gmail)
    assert result["server"] == "smtp.gmail.com" and result["login"] == "accepted"

    # 2-Step Verification on, and the Google password given
    refuse_login(monkeypatch, 534, "5.7.9 Application-specific password required.")
    with pytest.raises(RuntimeError, match="Gmail wants an app password") as e:
        cfg.check_login(GmailNotificationConfig, gmail)
    assert "apppasswords" in str(e.value) and "my-google-password" not in str(e.value)

    # refused, and the password is not one of Gmail's app passwords
    refuse_login(monkeypatch, 535, "5.7.8 Username and Password not accepted.")
    with pytest.raises(RuntimeError, match="probably the account's password"):
        cfg.check_login(GmailNotificationConfig, gmail)
    # refused with an app password: the address may be wrong
    monkeypatch.setenv("GMAIL_SMTP_PASSWORD", APP_PASSWORD)
    with pytest.raises(RuntimeError, match="the Gmail address the app password was made for"):
        cfg.check_login(GmailNotificationConfig, gmail)


# --- through aimm-configure -------------------------------------------------------------------


def test_the_tools_and_playbook() -> None:
    tools = {t["name"]: t for t in GmailNotificationConfig.configure_tools("gmail")}
    assert set(tools) == {"check_login", "send_test"} and tools["send_test"]["confirm"]
    assert "app password" in tools["check_login"]["help"]
    playbook = GmailNotificationConfig.playbook("email")
    assert "gmail.check_login" in playbook and "GMAIL_SMTP_PASSWORD" in playbook
    assert GmailNotificationConfig.playbook("ai") == ""


async def test_the_configure_chat_runs_the_tools(
    tmp_path: Path, smtp: FakeSMTPServer, monkeypatch: pytest.MonkeyPatch
) -> None:
    configure = pytest.importorskip("aimm_configure")
    monkeypatch.setenv("GMAIL_SMTP_PASSWORD", APP_PASSWORD)
    path = tmp_path / "config.toml"
    path.write_text(
        '[email.gmail]\nsmtp_username = "me@gmail.com"\n'
        'smtp_password = "${GMAIL_SMTP_PASSWORD}"\n[user]\nemail = "me@gmail.com"\n'
    )

    class Yes:
        async def say(self, text: str, kind: str = "info") -> None:
            pass

        async def ask(self, prompt: str) -> str:
            raise EOFError

        async def confirm(self, prompt: str) -> bool:
            return True

    tools = configure.ConfigTools(path, ui=Yes())
    assert {"gmail.check_login", "gmail.send_test", "smtp.check_login"} <= set(tools.plugin_tools)
    result = await tools.call("gmail.check_login", {})
    assert result["login"] == "accepted" and result["server"] == "smtp.gmail.com"
    assert smtp.connections[0]["login"] == ("me@gmail.com", APP_PASSWORD)

    assert (await tools.call("gmail.send_test", {}))["sent"] is True
    assert (await configure.ConfigTools(path).call("gmail.send_test", {}))["confirm_required"]
    assert len(smtp.messages) == 1

    refuse_login(monkeypatch, 534, "5.7.9 Application-specific password required.")
    error = (await tools.call("gmail.check_login", {}))["error"]
    assert "Gmail wants an app password" in error and APP_PASSWORD not in error

    guide = tools.guide("email")
    assert "gmail.check_login" in guide["tools"] and "gmail.check_login" in guide["playbook"]
    assert "smtp.check_login" in guide["playbook"]
