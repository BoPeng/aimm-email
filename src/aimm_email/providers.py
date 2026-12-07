"""The providers besides Gmail, as their own help pages gave their settings (December 2026).

Outlook.com and Hotmail are not here: they no longer accept a password over SMTP. Microsoft
365 turns that off by default too.
"""

from __future__ import annotations

from typing import ClassVar

from .known import KnownProvider


class YahooEmail(KnownProvider):
    notify_method = "yahoo"
    display_name = "Yahoo Mail"
    type_description = "email through a Yahoo account, with an app password"
    server_name: ClassVar[str] = "smtp.mail.yahoo.com"
    domain = "yahoo.com"
    password_env = "YAHOO_SMTP_PASSWORD"
    password_url = "https://login.yahoo.com/account/security"
    note = "Yahoo does not offer app passwords to every account."


class AOLEmail(KnownProvider):
    notify_method = "aol"
    display_name = "AOL Mail"
    type_description = "email through an AOL account, with an app password"
    server_name = "smtp.aol.com"
    domain = "aol.com"
    password_env = "AOL_SMTP_PASSWORD"
    password_url = "https://login.aol.com/myaccount/security"
    note = "AOL does not offer app passwords to every account."


class ICloudEmail(KnownProvider):
    notify_method = "icloud"
    display_name = "iCloud Mail"
    type_description = "email through an Apple account, with an app-specific password"
    server_name = "smtp.mail.me.com"
    port = 587
    domain = "icloud.com"
    password_env = "ICLOUD_SMTP_PASSWORD"
    password_name = "app-specific password"
    password_url = "https://account.apple.com (Sign-In and Security)"
    note = "It needs two-factor authentication."


class ZohoEmail(KnownProvider):
    notify_method = "zoho"
    display_name = "Zoho Mail"
    type_description = "email through a Zoho account"
    server_name = "smtp.zoho.com"
    domain = "zohomail.com"
    password_env = "ZOHO_SMTP_PASSWORD"
    password_name = "password (an app password with two-factor authentication)"
    password_url = "https://accounts.zoho.com/home#security/app_password"
    note = (
        'A paid account with its own domain uses smtp_server = "smtppro.zoho.com", and '
        "other data centers have their own servers (Zoho's server settings show yours)."
    )


class SohuEmail(KnownProvider):
    notify_method = "sohu"
    display_name = "Sohu Mail"
    type_description = "email through a Sohu account, with its independent password"
    server_name = "smtp.sohu.com"
    domain = "sohu.com"
    password_env = "SOHU_SMTP_PASSWORD"
    password_name = "independent password (独立密码)"
    password_url = "https://mail.sohu.com (turn on SMTP in the settings)"


class QQEmail(KnownProvider):
    notify_method = "qq"
    display_name = "QQ Mail"
    type_description = "email through a QQ account, with an authorization code"
    server_name = "smtp.qq.com"
    domain = "qq.com"
    password_env = "QQ_SMTP_PASSWORD"
    password_name = "authorization code (授权码)"
    password_url = "https://mail.qq.com (turn on SMTP under account and security)"
    note = "Changing the QQ password cancels the code."


class NetEaseEmail(KnownProvider):
    notify_method = "163"
    display_name = "163 Mail"
    type_description = "email through a NetEase 163 account, with an authorization code"
    server_name = "smtp.163.com"
    domain = "163.com"
    # a variable's name cannot start with a digit
    password_env = "NETEASE_SMTP_PASSWORD"
    password_name = "authorization code (授权码)"
    password_url = "https://mail.163.com (turn on SMTP under POP3/SMTP/IMAP)"
    note = "The code is shown only once."


class FastmailEmail(KnownProvider):
    notify_method = "fastmail"
    display_name = "Fastmail"
    type_description = "email through a Fastmail account, with an app password"
    server_name = "smtp.fastmail.com"
    domain = "fastmail.com"
    password_env = "FASTMAIL_SMTP_PASSWORD"
    password_url = (
        "Settings, Privacy & Security, Manage app passwords at https://app.fastmail.com"
    )
    note = "Basic plans have no SMTP."


class GMXEmail(KnownProvider):
    notify_method = "gmx"
    display_name = "GMX"
    type_description = "email through a GMX account"
    server_name = "mail.gmx.com"
    port = 587
    domain = "gmx.com"
    password_env = "GMX_SMTP_PASSWORD"
    password_name = "password (an app password with two-factor authentication)"
    password_url = "https://www.gmx.com (Security Options)"
    note = "Turn on POP3/IMAP access in GMX's settings first."

    def default_server(self: "GMXEmail") -> str:
        # German, Austrian and Swiss addresses are on the German service
        german = (
            (self.smtp_username or "").lower().endswith((".de", ".net", ".at", ".ch"))
        )
        return "mail.gmx.net" if german else self.server_name


class YandexEmail(KnownProvider):
    notify_method = "yandex"
    display_name = "Yandex Mail"
    type_description = "email through a Yandex account, with an app password"
    server_name = "smtp.yandex.com"
    domain = "yandex.com"
    password_env = "YANDEX_SMTP_PASSWORD"
    password_url = "https://id.yandex.com/security"
    note = (
        "Allow app passwords in the mail client settings too; a new one can take a few hours "
        "to work."
    )

    def login_name(self: "YandexEmail") -> str:
        name = self.smtp_username or ""
        local, _, domain = name.partition("@")
        return local if domain.lower() == "yandex.com" else name
