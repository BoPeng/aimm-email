# aimm-email

Email notifications for [AI Marketplace Monitor](https://github.com/BoPeng/aimm-core)
(aimm).

aimm searches marketplaces for the items you describe, has an AI rate the listings it finds,
and tells you about the good ones. This plugin lets it tell you by email: each alert is an
HTML email with the listings (title and link, price, location, what aimm knows about the
seller, the AI's rating and comment, and the photo), with a plain-text part for mail clients
without HTML. The daily digest by email is the full one: every item with its matches,
updates and rejected listings. The short digests of other channels (a phone push) then say
that the rest is in the email digest.

## Install

```bash
pip install aimm-email
```

The plugin serves `[email.*]` sections: `[email.gmail]` for a Gmail account, and a section of
any other name for an SMTP server (`type = "smtp"`).

## Any SMTP server

```toml
[email.mail]
smtp_server = "smtp.example.com"
smtp_port = 587                       # the default; 465 for TLS from the start
smtp_username = "me@example.com"
smtp_password = "${SMTP_PASSWORD}"    # read from the environment
# smtp_from = "me@example.com"        # the sender; smtp_username by default

[user]
email = "me@example.com"              # or a list: ["me@example.com", "you@example.com"]
```

- Who receives (`email`) is normally in `[user]`; a section may set its own.
- Port 465 uses TLS from the start; any other port uses STARTTLS.
- Without `smtp_server`, aimm uses `smtp.<domain of the sender>`. Without `smtp_username`,
  it logs in as the sender. Without `smtp_from`, the sender is `smtp_username` if it is an
  address, else the first recipient.
- `[user]` receives every email and notification section, or those in `notify_with`
  (`notify_with = ["email.mail"]`).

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
setup with `smtp.check_login` or `gmail.check_login`: it connects, logs in and quits without
sending anything, and says what is wrong when the login is refused (for Gmail, most often the
Google password given instead of an app password). `smtp.send_test` and `gmail.send_test`
send a test email once you agree.

## The daily digest

Add `digest_at` to the section that should send it:

```toml
[email.mail]
# ...
digest_at = "08:00"
```

## Hosted

The password is a secret: a tenant's file may not set `smtp_password`, so it belongs in the
deployment's base config, and a tenant's `[user]` names only its address.

## License

AGPL-3.0-or-later.
