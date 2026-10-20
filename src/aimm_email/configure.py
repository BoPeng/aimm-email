"""The tools and playbook text the email channels add to aimm's configure chat.

aimm-configure calls ``configure_tools`` and ``playbook`` of ``EmailNotificationConfig``
(``email``) and ``GmailNotificationConfig`` (``gmail``); the tools are plain dicts, so this
module needs no import of aimm-configure. Each ``run`` gets the values in effect of the section
(with ``[user]``'s values under it, ``${VAR}`` read); it never changes the configuration.
"""

import os
import re
import smtplib
from dataclasses import fields
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Mapping, Type

if TYPE_CHECKING:
    from .channel import EmailNotificationConfig

# the password an [notification.email] section names in its starter config
SMTP_PASSWORD_ENV = "SMTP_PASSWORD"
GMAIL_HOSTS = ("gmail.com", "googlemail.com")
APP_PASSWORDS_URL = "https://myaccount.google.com/apppasswords"
TEST_TITLE = "AI Marketplace Monitor test"
TEST_MESSAGE = (
    "This is a test email from AI Marketplace Monitor. If you can read it, email "
    "notifications work."
)


def channel(
    cls: Type["EmailNotificationConfig"], section: Mapping[str, Any]
) -> "EmailNotificationConfig":
    """The channel of a section's values, with what it needs to log in."""
    from .channel import GMAIL_PASSWORD_ENV, GmailNotificationConfig

    allowed = {f.name for f in fields(cls)} - {"name"}
    values = {k: v for k, v in section.items() if k in allowed and v is not None}
    gmail = issubclass(cls, GmailNotificationConfig)
    if not gmail and not values.get("smtp_password"):
        values["smtp_password"] = os.environ.get(SMTP_PASSWORD_ENV) or None
    mail = cls.from_section(cls.notify_method, values)
    if gmail and not mail.smtp_username:
        raise ValueError("Set smtp_username to the Gmail address first.")
    if not mail.smtp_password:
        env = GMAIL_PASSWORD_ENV if gmail else SMTP_PASSWORD_ENV
        raise ValueError(
            f'There is no password: set smtp_password (e.g. "${{{env}}}") or the environment '
            f"variable {env}."
        )
    if not mail.smtp_username and not mail.smtp_from and not mail.recipients():
        raise ValueError("Set smtp_username (the account to log in as) first.")
    return mail


def is_gmail(host: str) -> bool:
    return any(host == h or host.endswith(f".{h}") for h in GMAIL_HOSTS)


def _login_refused(mail: "EmailNotificationConfig", host: str, reason: str) -> str:
    """Why the server refused to log in, and what to do, for the AI to tell the user."""
    if not is_gmail(host):
        return (
            f"{host} refused the username and password: {reason}. Check smtp_username and "
            "the password; some providers (Outlook, Yahoo, iCloud) also want an app password "
            "instead of the account's password."
        )
    password = re.sub(r"\s", "", mail.smtp_password or "")
    looks_like_app_password = bool(re.fullmatch(r"[A-Za-z]{16}", password))
    advice = (
        "Gmail takes an app password, not the Google account's password: turn on 2-Step "
        f"Verification, create an app password at {APP_PASSWORDS_URL} and use its 16 letters."
    )
    if "5.7.9" in reason or "Application-specific password" in reason:
        return f"Gmail wants an app password: {reason}. {advice}"
    if not looks_like_app_password:
        return (
            f"Gmail refused the login: {reason}. The password is not 16 letters, so it "
            f"is probably the account's password. {advice}"
        )
    return (
        f"Gmail refused the login: {reason}. Check that smtp_username is the Gmail address "
        f"the app password was made for, or make a new app password at {APP_PASSWORDS_URL}."
    )


def check_login(
    cls: Type["EmailNotificationConfig"], section: Mapping[str, Any]
) -> Dict[str, Any]:
    """Connect, secure the connection, log in and quit, without sending anything."""
    from .channel import SSL_PORT, LoginError, _redact

    mail = channel(cls, section)
    host, port = mail.server()
    try:
        with mail.smtp_session():
            pass
    except LoginError as e:
        raise RuntimeError(_login_refused(mail, host, str(e))) from None
    except smtplib.SMTPNotSupportedError:
        raise RuntimeError(
            f"{host}:{port} does not offer STARTTLS: try smtp_port = {SSL_PORT} (TLS from the "
            "start), or check smtp_server."
        ) from None
    except (smtplib.SMTPException, OSError) as e:
        hint = (
            f" Check smtp_server and smtp_port ({port}: "
            + ("TLS from the start" if port == SSL_PORT else "STARTTLS")
            + ")."
        )
        raise RuntimeError(
            f"Could not log in at {host}:{port}: {type(e).__name__}: "
            f"{_redact(str(e), mail.smtp_password)}.{hint}"
        ) from None
    return {
        "server": host,
        "port": port,
        "security": "TLS" if port == SSL_PORT else "STARTTLS",
        "login": "accepted",
    }


def send_test(cls: Type["EmailNotificationConfig"], section: Mapping[str, Any]) -> Dict[str, Any]:
    """Send a test email to the recipients, through the channel's own code."""
    mail = channel(cls, section)
    recipients = mail.recipients()
    if not recipients:
        raise ValueError("There is no recipient: set email in [user].")
    if not mail.send_message(TEST_TITLE, TEST_MESSAGE):
        host, _ = mail.server()
        raise RuntimeError(
            f"{host} refused to log in, so nothing was sent: run check_login for the reason."
        )
    return {"sent": True, "to": recipients}


def tools(cls: Type["EmailNotificationConfig"], provider: str) -> List[Dict[str, Any]]:
    def bound(run: Callable[..., Dict[str, Any]]) -> Callable[..., Dict[str, Any]]:
        return lambda section: run(cls, section)

    gmail = provider == "gmail" or cls.notify_method == "gmail"
    what = "the Gmail address and app password" if gmail else "the SMTP server and account"
    return [
        {
            "name": "check_login",
            "help": (
                f"Check {what}: connect, secure the connection, log in and quit, without "
                "sending anything. Says what is wrong when the login is refused"
                + (" (e.g. the Google password instead of an app password)." if gmail else ".")
            ),
            "args": {},
            "run": bound(check_login),
        },
        {
            "name": "send_test",
            "help": "Send a test email to the address(es) in email of [user].",
            "args": {},
            "run": bound(send_test),
            "confirm": "Send a test email to your address?",
        },
    ]


def playbook(cls: Type["EmailNotificationConfig"], kind: str) -> str:
    from .channel import GMAIL_PASSWORD_ENV, GmailNotificationConfig

    if kind != "notification":
        return ""
    if issubclass(cls, GmailNotificationConfig):
        return (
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
    return (
        "- An email section says how mail is sent: smtp_server (smtp.<domain of the sender> by "
        "default), smtp_port (587, STARTTLS; 465 for TLS from the start), smtp_username and "
        f'smtp_password = "${{{SMTP_PASSWORD_ENV}}}" (a secret: an environment variable). For '
        "a Gmail account, prefer a gmail section.\n"
        "- Who receives is email in [user] (one address or a list), not in the section.\n"
        "- Run email.check_login (it logs in and quits, sending nothing) to check the server, "
        "port and password, then offer email.send_test."
    )
