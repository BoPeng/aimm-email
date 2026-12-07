# aimm-email

Email notifications for [AI Marketplace Monitor](https://github.com/BoPeng/aimm-core)
(aimm).

aimm sends email through any SMTP server on its own, with an `[email.<name>]` section (see
[aimm](https://github.com/BoPeng/aimm-core#email)). This plugin adds providers whose server
and sign-in are known, so that a section needs only your address and password.

## Install

```bash
pip install aimm-email
```

## Use

```toml
[email.sohu]                       # or gmail, yahoo, zoho, ... (below)
smtp_username = "me@sohu.com"
smtp_password = "${SOHU_SMTP_PASSWORD}"   # the default: you may leave it out
```

That is all: the server and port are the provider's, and the email goes to your own address
unless `[user]` names another (`email = "you@example.com"`). The password is usually not the
one you sign in to the website with:

| Section | Server | Password | Variable |
| --- | --- | --- | --- |
| `[email.gmail]` | smtp.gmail.com:587 | app password | `GMAIL_SMTP_PASSWORD` |
| `[email.yahoo]` | smtp.mail.yahoo.com:465 | app password | `YAHOO_SMTP_PASSWORD` |
| `[email.aol]` | smtp.aol.com:465 | app password | `AOL_SMTP_PASSWORD` |
| `[email.icloud]` | smtp.mail.me.com:587 | app-specific password | `ICLOUD_SMTP_PASSWORD` |
| `[email.zoho]` | smtp.zoho.com:465 | password, or app password with 2FA | `ZOHO_SMTP_PASSWORD` |
| `[email.sohu]` | smtp.sohu.com:465 | independent password (独立密码) | `SOHU_SMTP_PASSWORD` |
| `[email.qq]` | smtp.qq.com:465 | authorization code (授权码) | `QQ_SMTP_PASSWORD` |
| `[email.163]` | smtp.163.com:465 | authorization code (授权码) | `NETEASE_SMTP_PASSWORD` |
| `[email.fastmail]` | smtp.fastmail.com:465 | app password (not on Basic plans) | `FASTMAIL_SMTP_PASSWORD` |
| `[email.gmx]` | mail.gmx.com:587 (mail.gmx.net for .de, .net, .at, .ch) | password, or app password with 2FA | `GMX_SMTP_PASSWORD` |
| `[email.yandex]` | smtp.yandex.com:465 | app password | `YANDEX_SMTP_PASSWORD` |

Set `smtp_server` for another server of the same provider, such as `smtppro.zoho.com` for a
paid Zoho domain. Outlook.com and Hotmail are not listed because they no longer accept a
password over SMTP, and Microsoft 365 turns that off by default.

## Gmail

```toml
[email.gmail]
smtp_username = "me@gmail.com"
# smtp_password = "${GMAIL_SMTP_PASSWORD}"   # the default

[user]
email = "me@gmail.com"
```

`[email.gmail]` (or any email section with `type = "gmail"`) uses Gmail's server and port.
Gmail needs an **app password**, not your Google password:

1. Turn on 2-Step Verification for your Google account.
2. Open <https://myaccount.google.com/apppasswords> and create an app password (name it
   e.g. aimm).
3. Set the 16 letters it shows as the environment variable `GMAIL_SMTP_PASSWORD`, or as
   `smtp_password` in the config.

## In aimm's configure chat

With [aimm-configure](https://github.com/BoPeng/aimm-configure) installed, the chat checks a
setup with `gmail.check_login`: it connects, logs in and quits without sending anything, and
says what is wrong when the login is refused (most often the Google password given instead of
an app password). `gmail.send_test` sends a test email once you agree.

## License

AGPL-3.0-or-later.
