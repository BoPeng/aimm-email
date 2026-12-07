"""``[email.gmail]``: aimm's smtp email with Gmail's server and sign-in.

Gmail's server and port, the account's address as ``smtp_username`` and an app password
(``GMAIL_SMTP_PASSWORD`` by default). It is chosen by name (``[email.gmail]``) or
``type = "gmail"``.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Any, ClassVar, Dict, List, Mapping, Type

from aimm_core.mail import EmailNotificationConfig

GMAIL_SMTP_SERVER = "smtp.gmail.com"
GMAIL_PORT = 587
GMAIL_PASSWORD_ENV = "GMAIL_SMTP_PASSWORD"
APP_PASSWORDS_URL = "https://myaccount.google.com/apppasswords"
PLAYBOOK = (
    "- For a Gmail account, use a gmail section: smtp_username is the Gmail address; "
    "Gmail's server and port need no setting.\n"
    "- The password is a Gmail app password, never the Google account's password: the "
    f"user turns on 2-Step Verification, creates one at {APP_PASSWORDS_URL}, and puts "
    f"its 16 letters in the environment variable {GMAIL_PASSWORD_ENV} (read by default; "
    f'or smtp_password = "${{{GMAIL_PASSWORD_ENV}}}" in the base config).\n'
    "- Who receives is email in [user] (one address or a list).\n"
    "- Run gmail.check_login (it logs in and quits, sending nothing) before saving: it "
    "says when Gmail wants an app password. Then offer gmail.send_test."
)


@dataclass
class GmailNotificationConfig(EmailNotificationConfig):
    """Email through a Gmail account: Gmail's server, the address and an app password.

    Gmail's options are smtp's. They have no role here, so that a section that names no
    type is detected as ``smtp`` (by its smtp_* options), not as both.
    """

    notify_method = "gmail"
    is_default: ClassVar[bool] = False
    display_name = "Gmail"
    type_description = "email through a Gmail account, with an app password"
    password_env: ClassVar[str] = GMAIL_PASSWORD_ENV
    check_what: ClassVar[str] = "the Gmail address and app password"
    check_hint: ClassVar[str] = " (e.g. the Google password instead of an app password)"

    email: List[str] | None = field(default=None)
    smtp_server: str | None = field(default=None)
    smtp_port: int | None = field(default=None)
    smtp_username: str | None = field(default=None)
    smtp_password: str | None = field(default=None)
    smtp_from: str | None = field(default=None)

    def handle_smtp_server(self: "GmailNotificationConfig") -> None:
        if self.smtp_server is None:
            self.smtp_server = GMAIL_SMTP_SERVER
        super().handle_smtp_server()

    def handle_smtp_port(self: "GmailNotificationConfig") -> None:
        if self.smtp_port is None:
            self.smtp_port = GMAIL_PORT
        super().handle_smtp_port()

    def handle_smtp_password(self: "GmailNotificationConfig") -> None:
        if self.smtp_password is None:
            self.smtp_password = os.environ.get(GMAIL_PASSWORD_ENV) or None
        super().handle_smtp_password()

    def check_settings(self: "GmailNotificationConfig") -> None:
        if not self.smtp_username:
            raise ValueError("Set smtp_username to the Gmail address first.")

    def login_refused(self: "GmailNotificationConfig", host: str, reason: str) -> str:
        """Why Gmail refused to log in, and what to do, for the AI to tell the user."""
        password = re.sub(r"\s", "", self.smtp_password or "")
        advice = (
            "Gmail takes an app password, not the Google account's password: turn on 2-Step "
            f"Verification, create an app password at {APP_PASSWORDS_URL} and use its 16 letters."
        )
        if "5.7.9" in reason or "Application-specific password" in reason:
            return f"Gmail wants an app password: {reason}. {advice}"
        if not re.fullmatch(r"[A-Za-z]{16}", password):
            return (
                f"Gmail refused the login: {reason}. The password is not 16 letters, so it "
                f"is probably the account's password. {advice}"
            )
        return (
            f"Gmail refused the login: {reason}. Check that smtp_username is the Gmail address "
            f"the app password was made for, or make a new app password at {APP_PASSWORDS_URL}."
        )

    @classmethod
    def playbook(cls: Type["GmailNotificationConfig"], kind: str) -> str:
        return PLAYBOOK if kind == "email" else ""

    @classmethod
    def starter_config(cls: Type["GmailNotificationConfig"], name: str = "") -> str:
        header = (
            f'[email.{name}]\ntype = "gmail"\n' if name and name != "gmail" else "[email.gmail]\n"
        )
        return (
            header + 'smtp_username = "me@gmail.com"\n'
            f'# smtp_password = "${{{GMAIL_PASSWORD_ENV}}}"   # an app password; the default\n'
            '# who receives is in [user]: email = "me@gmail.com"\n'
        )

    @classmethod
    def option_help(cls: Type["GmailNotificationConfig"]) -> Mapping[str, Any]:
        return {
            **super().option_help(),
            "smtp_server": f"{GMAIL_SMTP_SERVER}, Gmail's server; no need to set it.",
            "smtp_port": f"{GMAIL_PORT}, Gmail's STARTTLS port; no need to set it.",
            "smtp_username": "Your Gmail address, e.g. me@gmail.com.",
            "smtp_password": (
                "A Gmail app password, not your Google password: turn on 2-Step Verification "
                "for your Google account, open https://myaccount.google.com/apppasswords, "
                "create an app password (named e.g. aimm), and set the 16 letters it shows as "
                f"the environment variable {GMAIL_PASSWORD_ENV} (the default), or as "
                f'smtp_password = "${{{GMAIL_PASSWORD_ENV}}}" in the base config.'
            ),
            "smtp_from": "Your Gmail address (the default), or an alias of the account.",
        }

    @classmethod
    def form_schema(cls: Type["GmailNotificationConfig"]) -> List[Dict[str, Any]]:
        help_ = cls.option_help()
        return [
            {
                "key": "smtp_username",
                "label": "Gmail address",
                "type": "text",
                "required": True,
                "help": help_["smtp_username"],
            },
            {
                "key": "smtp_password",
                "label": "App password",
                "type": "password",
                "help": help_["smtp_password"],
            },
            {
                "key": "smtp_from",
                "label": "From",
                "type": "text",
                "advanced": True,
                "help": help_["smtp_from"],
            },
        ]
