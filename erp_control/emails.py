"""Panel emails in the Deskanion look (2026-12-11): thin jinja methods for Frappe's own sign-in emails.

The words and layout live once, in erp_core/email_layout.py. Frappe loads jinja methods only from apps
installed on the site, and the admin site does not install erp_core, so these two call it directly
(erp_core is in every image)."""


def dk_password_reset_email(**kwargs):
    from erp_core import email_layout

    return email_layout.dk_password_reset_email(**kwargs)


def dk_sign_in_link_email(**kwargs):
    from erp_core import email_layout

    return email_layout.dk_sign_in_link_email(**kwargs)
