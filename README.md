# aimm-email

Email notifications for [AI Marketplace Monitor](https://github.com/BoPeng/aimm-core)
(aimm).

aimm sends email through any SMTP server on its own, with an `[email.<name>]` section (see
[aimm](https://github.com/BoPeng/aimm-core#email)). This plugin adds providers whose server
and sign-in are known, so that a section needs only your account: for now, Gmail.

## Install

```bash
pip install aimm-email
```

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
