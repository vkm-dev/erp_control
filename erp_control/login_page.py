"""Admin panel sign-in page (2026-12-10): the same look as the shops (public/css/login.css and
public/js/login_page.js, copies of erp_core's; tests/test_login_page.py checks they match),
with the panel's own name and a line saying it is the admin panel."""

import json

import frappe


def update_website_context(context):
    if context.get("path") != "login":
        return
    name = frappe.get_website_settings("app_name") or "Deskanion"
    data = {"name": name.strip(), "note": "Sign in to the admin panel."}
    text = json.dumps(data).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    context["body_include"] = (context.get("body_include") or "") + (
        f'<script type="application/json" id="erp-login-brand">{text}</script>')
