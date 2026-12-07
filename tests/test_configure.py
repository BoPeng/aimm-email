"""The configure chat's email tools: check the login and send a test, with SMTP faked."""

from __future__ import annotations

import smtplib
from pathlib import Path
from typing import Any, Dict, Type

import pytest

from aimm_email import EmailNotificationConfig, GmailNotificationConfig
from aimm_email import configure as cfg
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


def tool(cls: Type[EmailNotificationConfig], provider: str, name: str) -> Any:
    return {t["name"]: t for t in cls.configure_tools(provider)}[name]


def test_the_tools_and_playbooks_are_offered() -> None:
    for cls, provider in ((EmailNotificationConfig, "smtp"), (GmailNotificationConfig, "gmail")):
        tools = {t["name"]: t for t in cls.configure_tools(provider)}
        assert set(tools) == {"check_login", "send_test"}
        assert "confirm" not in tools["check_login"] and tools["send_test"]["confirm"]
        assert f"{provider}.check_login" in cls.playbook("email")
        assert cls.playbook("notification") == ""
        assert cls.playbook("ai") == ""
    assert "app password" in tool(GmailNotificationConfig, "gmail", "check_login")["help"]
    assert "GMAIL_SMTP_PASSWORD" in GmailNotificationConfig.playbook("email")
    assert "SMTP_PASSWORD" in EmailNotificationConfig.playbook("email")


def test_check_login_logs_in_and_quits_without_sending(smtp: FakeSMTPServer) -> None:
    result = tool(EmailNotificationConfig, "smtp", "check_login")["run"](SECTION)
    assert result == {
        "server": "smtp.example.com",
        "port": 587,
        "security": "STARTTLS",
        "login": "accepted",
    }
    assert smtp.connections[0]["starttls"] is True
    assert smtp.connections[0]["login"] == ("me@example.com", PASSWORD)
    assert smtp.messages == []

    result = cfg.check_login(EmailNotificationConfig, {**SECTION, "smtp_port": 465})
    assert result["security"] == "TLS" and smtp.connections[1]["ssl"] is True


def test_the_password_comes_from_the_environment(
    smtp: FakeSMTPServer, monkeypatch: pytest.MonkeyPatch
) -> None:
    section = {k: v for k, v in SECTION.items() if k != "smtp_password"}
    with pytest.raises(ValueError, match="SMTP_PASSWORD"):
        cfg.check_login(EmailNotificationConfig, section)
    monkeypatch.setenv("SMTP_PASSWORD", PASSWORD)
    cfg.check_login(EmailNotificationConfig, section)
    assert smtp.connections[0]["login"] == ("me@example.com", PASSWORD)


def test_a_refused_login_is_explained_without_the_password(
    smtp: FakeSMTPServer, monkeypatch: pytest.MonkeyPatch
) -> None:
    refuse_login(monkeypatch, 535, "5.7.8 Authentication failed")
    with pytest.raises(RuntimeError, match="refused the username and password") as e:
        cfg.check_login(EmailNotificationConfig, SECTION)
    assert PASSWORD not in str(e.value) and "5.7.8" in str(e.value)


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
    # an email section on Gmail's server is told the same
    with pytest.raises(RuntimeError, match="Gmail"):
        cfg.check_login(
            EmailNotificationConfig,
            {**gmail, "smtp_server": "smtp.gmail.com", "smtp_password": "hunter22"},
        )


def test_connection_errors_name_the_server(
    smtp: FakeSMTPServer, monkeypatch: pytest.MonkeyPatch
) -> None:
    def no_starttls(self: Any, **kwargs: Any) -> None:
        raise smtplib.SMTPNotSupportedError("STARTTLS extension not supported by server.")

    monkeypatch.setattr(smtplib.SMTP, "starttls", no_starttls)
    with pytest.raises(RuntimeError, match="does not offer STARTTLS: try smtp_port = 465"):
        cfg.check_login(EmailNotificationConfig, SECTION)

    def unreachable(self: Any, *args: Any, **kwargs: Any) -> None:
        raise OSError(f"connection refused ({PASSWORD})")

    monkeypatch.setattr(smtplib.SMTP, "__init__", unreachable)
    with pytest.raises(RuntimeError, match=r"Could not log in at smtp\.example\.com:587") as e:
        cfg.check_login(EmailNotificationConfig, SECTION)
    assert PASSWORD not in str(e.value)


def test_send_test_sends_through_the_channel(
    smtp: FakeSMTPServer, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(ValueError, match="no recipient"):
        cfg.send_test(EmailNotificationConfig, {**SECTION, "email": None})
    result = tool(EmailNotificationConfig, "smtp", "send_test")["run"](SECTION)
    assert result == {"sent": True, "to": ["me@example.com"]}
    msg = smtp.messages[0]["msg"]
    assert msg["Subject"] == cfg.TEST_TITLE and smtp.messages[0]["to"] == ["me@example.com"]

    refuse_login(monkeypatch, 535, "no")
    with pytest.raises(RuntimeError, match="refused to log in, so nothing was sent"):
        cfg.send_test(EmailNotificationConfig, SECTION)


# --- through aimm-configure -------------------------------------------------------------------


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


def test_only_one_login_method_is_tried(
    smtp: FakeSMTPServer, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Gmail closes the connection after a refused login: smtplib's next method would hide
    # the refusal behind SMTPServerDisconnected
    features = {"auth": "LOGIN PLAIN XOAUTH2 OAUTHBEARER"}
    monkeypatch.setattr(smtplib.SMTP, "esmtp_features", features, raising=False)
    cfg.check_login(EmailNotificationConfig, SECTION)
    assert features["auth"] == "PLAIN"
