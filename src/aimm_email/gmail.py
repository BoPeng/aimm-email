"""``[email.gmail]``: aimm's smtp email with Gmail's server and sign-in.

Gmail's server and port, the account's address as ``smtp_username`` and an app password
(``GMAIL_SMTP_PASSWORD`` by default). It is chosen by name (``[email.gmail]``) or
``type = "gmail"``.
"""

from __future__ import annotations

import re
from typing import ClassVar, Type

from .known import KnownProvider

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


class GmailNotificationConfig(KnownProvider):
    """Email through a Gmail account: Gmail's server, the address and an app password."""

    notify_method = "gmail"
    display_name = "Gmail"
    type_description = "email through a Gmail account, with an app password"
    password_env: ClassVar[str] = GMAIL_PASSWORD_ENV
    server_name = GMAIL_SMTP_SERVER
    port = GMAIL_PORT
    domain = "gmail.com"
    password_url = APP_PASSWORDS_URL
    check_what: ClassVar[str] = "the Gmail address and app password"
    check_hint: ClassVar[str] = " (e.g. the Google password instead of an app password)"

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
