"""aimm's smtp email with a provider's settings filled in.

A section needs only the account's address (``smtp_username``) and its password
(``smtp_password``, or the provider's environment variable). The server and port are the
provider's, and the email goes to the account's own address unless ``[user]`` names another.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, ClassVar, Dict, List, Mapping, Type

from aimm_core.mail import EmailNotificationConfig


@dataclass
class KnownProvider(EmailNotificationConfig):
    """A provider whose server is known: a subclass sets the class variables.

    The SMTP options are aimm's smtp's, without a role, so that a section of its own server
    is not taken for a provider's.
    """

    is_default: ClassVar[bool] = False
    required_fields: ClassVar[List[str]] = ["smtp_username", "smtp_password"]

    server_name: ClassVar[str] = ""
    port: ClassVar[int] = 465
    # a domain of the provider, for the examples
    domain: ClassVar[str] = ""
    # what the provider calls the password for SMTP, where to make it, and what else to know
    password_name: ClassVar[str] = "app password"
    password_url: ClassVar[str] = ""
    note: ClassVar[str] = ""

    email: List[str] | None = field(default=None)
    smtp_server: str | None = field(default=None)
    smtp_port: int | None = field(default=None)
    smtp_username: str | None = field(default=None)
    smtp_password: str | None = field(default=None)
    smtp_from: str | None = field(default=None)

    def __post_init__(self: "KnownProvider") -> None:
        """Fill in the provider's server and port, and the password of its variable."""
        super().__post_init__()
        self.smtp_server = self.smtp_server or self.default_server()
        self.smtp_port = self.smtp_port or self.port
        if self.smtp_password is None:
            self.smtp_password = os.environ.get(self.password_env) or None

    def handle_smtp_username(self: "KnownProvider") -> None:
        super().handle_smtp_username()
        if self.smtp_username is not None and "@" not in self.smtp_username:
            raise ValueError(
                f"{self.display_name}: smtp_username must be your full email address."
            )

    def default_server(self: "KnownProvider") -> str:
        return self.server_name

    def recipients(self: "KnownProvider") -> List[str]:
        if self.email:
            return list(self.email)
        return [self.smtp_username] if self.smtp_username else []

    def check_settings(self: "KnownProvider") -> None:
        if not self.smtp_username:
            raise ValueError(
                f"Set smtp_username to your {self.display_name} address first."
            )

    def login_refused(self: "KnownProvider", host: str, reason: str) -> str:
        return (
            f"{self.display_name} refused the login: {reason}. The password must be the "
            f"{self.password_name} ({self.password_url}), not the one you sign in to the "
            f"website with. {self.note}"
        ).strip()

    @classmethod
    def starter_config(cls: Type["KnownProvider"], name: str = "") -> str:
        kind = cls.notify_method
        header = (
            f'[email.{name}]\ntype = "{kind}"\n'
            if name and name != kind
            else f"[email.{kind}]\n"
        )
        return (
            header + f'smtp_username = "me@{cls.domain}"\n'
            f'# smtp_password = "${{{cls.password_env}}}"   # the {cls.password_name}; the default\n'
        )

    @classmethod
    def option_help(cls: Type["KnownProvider"]) -> Mapping[str, Any]:
        return {
            **super().option_help(),
            "email": "Who receives the emails, in [user]; your own address if unset.",
            "smtp_server": f"{cls.server_name}; no need to set it. {cls.note}".strip(),
            "smtp_port": f"{cls.port}; no need to set it.",
            "smtp_username": f"Your {cls.display_name} address, e.g. me@{cls.domain}.",
            "smtp_password": (
                f"The {cls.password_name}, not your website password: {cls.password_url}. Set "
                f"it as the environment variable {cls.password_env} (the default), or as "
                f'smtp_password = "${{{cls.password_env}}}" in the base config. {cls.note}'
            ).strip(),
            "smtp_from": "Your address (the default), or an alias of the account.",
        }

    @classmethod
    def form_schema(cls: Type["KnownProvider"]) -> List[Dict[str, Any]]:
        help_ = cls.option_help()
        form = [
            ("smtp_username", "Email address", "text", {"required": True}),
            ("smtp_password", cls.password_name.capitalize(), "password", {}),
            ("smtp_from", "From", "text", {"advanced": True}),
            ("smtp_server", "SMTP server", "text", {"advanced": True}),
        ]
        return [
            {"key": key, "label": label, "type": kind, "help": help_[key], **more}
            for key, label, kind, more in form
        ]

    @classmethod
    def playbook(cls: Type["KnownProvider"], kind: str) -> str:
        if kind != "email":
            return ""
        name = cls.notify_method
        return (
            f"- [email.{name}] needs only smtp_username and the {cls.password_name} "
            f'(smtp_password = "${{{cls.password_env}}}", the default; made at '
            f"{cls.password_url}). {cls.note} Run {name}.check_login (it sends nothing), then "
            f"offer {name}.send_test."
        )
