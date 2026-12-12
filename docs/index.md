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

## What it provides

- [Email](email.md): send email through Gmail, Yahoo, iCloud, Zoho and other providers: how to use a provider, and Gmail in particular
