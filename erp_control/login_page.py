"""Admin panel public pages (sign-in 2026-12-10; every public page 2026-12-11): the same look and script
as the shops (erp_core/public/css/deskanion.css and js/deskanion_web.js, loaded from erp_core's assets),
with the panel's own name, logo and a line saying it is the admin panel."""

import json

import frappe

LOGO = "/assets/erp_control/images/brand/deskanion-logo.svg"


def update_website_context(context):
    if "erp-login-brand" in (context.get("body_include") or ""):
        return
    name = frappe.get_website_settings("app_name") or "Deskanion"
    # "ask": the "You cannot open this page" line (2026-12-23); a shop's page says "Ask the Owner".
    data = {"name": name.strip(), "note": "Sign in to the admin panel.", "logo": LOGO,
            "ask": "Ask the platform administrator if you need it."}
    text = json.dumps(data).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    context["body_include"] = (context.get("body_include") or "") + (
        f'<script type="application/json" id="erp-login-brand">{text}</script>')
