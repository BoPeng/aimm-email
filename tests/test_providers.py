"""The providers with known settings: a section needs only the address and the password."""

from __future__ import annotations

import sys
from typing import Any, Dict

import pytest
from aimm_core.channels import email_section, supported_emails
from aimm_core.config import Config

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

from tests.conftest import PASSWORD

# provider: server, port, an address of it
SETTINGS = {
    "163": ("smtp.163.com", 465, "me@163.com"),
    "aol": ("smtp.aol.com", 465, "me@aol.com"),
    "fastmail": ("smtp.fastmail.com", 465, "me@fastmail.com"),
    "gmail": ("smtp.gmail.com", 587, "me@gmail.com"),
    "gmx": ("mail.gmx.com", 587, "me@gmx.com"),
    "icloud": ("smtp.mail.me.com", 587, "me@icloud.com"),
    "qq": ("smtp.qq.com", 465, "me@qq.com"),
    "sohu": ("smtp.sohu.com", 465, "me@sohu.com"),
    "yahoo": ("smtp.mail.yahoo.com", 465, "me@yahoo.com"),
    "yandex": ("smtp.yandex.com", 465, "me@yandex.com"),
    "zoho": ("smtp.zoho.com", 465, "me@zohomail.com"),
}


def load(text: str) -> Config:
    return Config.from_dict(tomllib.loads(text), partial=True)


@pytest.mark.parametrize("name", sorted(SETTINGS))
def test_a_username_and_a_password_are_all_it_takes(name: str, smtp: Any) -> None:
    server, port, address = SETTINGS[name]
    config = load(
        f'[email.{name}]\nsmtp_username = "{address}"\nsmtp_password = "{PASSWORD}"\n[user]\n'
    )
    ((channel,),) = [config.user.channels()]
    assert channel.name == f"email.{name}"
    assert channel.config.send_message("Hello", "A message")  # type: ignore[attr-defined]
    ((connection,),) = [smtp.connections]
    assert (connection["host"], connection["port"]) == (server, port)
    assert connection["ssl"] == (port == 465)
    # without [user] email, it goes to the account's own address
    ((message,),) = [smtp.messages]
    assert message["to"] == [address] and message["from"] == address


def test_the_users_address_wins_over_the_accounts(smtp: Any) -> None:
    config = load(
        f'[email.yahoo]\nsmtp_username = "me@yahoo.com"\nsmtp_password = "{PASSWORD}"\n'
        '[user]\nemail = "you@example.com"\n'
    )
    ((channel,),) = [config.user.channels()]
    assert channel.config.send_message("Hello", "A message")  # type: ignore[attr-defined]
    assert smtp.messages[0]["to"] == ["you@example.com"]


@pytest.mark.parametrize(
    ("name", "variable"),
    [("gmail", "GMAIL_SMTP_PASSWORD"), ("163", "NETEASE_SMTP_PASSWORD")]
    + [(n, f"{n.upper()}_SMTP_PASSWORD") for n in SETTINGS if n not in ("gmail", "163")],
)
def test_the_password_may_be_in_the_environment(
    name: str, variable: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(variable, PASSWORD)
    section = email_section(name, {"smtp_username": SETTINGS[name][2]})
    assert section.smtp_password == PASSWORD  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("name", "address", "server", "login"),
    [
        ("gmx", "me@gmx.de", "mail.gmx.net", "me@gmx.de"),
        # Yandex's own addresses log in with the part before the @
        ("yandex", "me@yandex.com", "smtp.yandex.com", "me"),
        ("yandex", "me@mydomain.com", "smtp.yandex.com", "me@mydomain.com"),
    ],
)
def test_what_depends_on_the_address(name: str, address: str, server: str, login: str) -> None:
    section: Any = email_section(name, {"smtp_username": address})
    assert section.server()[0] == server and section.login_name() == login


def test_the_sections_own_server_wins() -> None:
    values: Dict[str, Any] = {"smtp_server": "smtppro.zoho.eu", "smtp_port": 587}
    section: Any = email_section("zoho", values)
    assert section.server() == ("smtppro.zoho.eu", 587)


def test_a_username_is_an_address() -> None:
    with pytest.raises(ValueError, match="full email address"):
        email_section("qq", {"smtp_username": "me"})


@pytest.mark.parametrize("name", sorted(SETTINGS))
def test_each_guides_the_user_and_the_chat(name: str) -> None:
    cls: Any = supported_emails[name]
    assert cls.display_name and cls.type_description
    assert cls.starter_config().startswith(f"[email.{name}]\n")
    assert cls.password_env in cls.option_help()["smtp_password"]
    assert f"{name}.check_login" in cls.playbook("email") and cls.playbook("ai") == ""
    assert {t["name"] for t in cls.configure_tools(name)} == {
        "check_login",
        "send_test",
    }
    keys = [f["key"] for f in cls.form_schema()]
    assert keys[:2] == ["smtp_username", "smtp_password"]
    assert type(email_section(name, tomllib.loads(cls.starter_config())["email"][name])) is cls


def test_outlook_has_no_preset() -> None:
    # Outlook.com and Hotmail no longer accept a password over SMTP
    assert not {"outlook", "hotmail", "office365"} & set(supported_emails)
