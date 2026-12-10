"""The admin panel shows our own name and logo, Deskanion, never Frappe (2026-12-10, user request).

Only the panel (admin site) and its public pages (/start, /privacy) carry the Deskanion logo. Shop
sites never install erp_control and keep their own white-label shop mark (erp_mandi.shop_brand,
ADR-021). Masters of the logo live in erp-platform/docs/brand/; the copies here are the same
drawings without the embedded provenance block (smaller files).

Sets, only where the value is empty or still a Frappe default (a choice made in the panel is kept):
the name in the browser tab and on the sign-in page, the logo on the sign-in page, the loading
screen and the tab icon. Safe to run again (after install and every migrate, via setup.seed).
"""

import frappe

BRAND = "/assets/erp_control/images/brand/"
NAME = "Deskanion"
LOGO = BRAND + "deskanion-logo.svg"  # mark + name, wide: loading screen, page headers
MARK = BRAND + "deskanion-mark.svg"  # mark only, square: sign-in page, navbar
ICON = BRAND + "deskanion-icon.svg"  # mark on a blue tile: app tile in the desk
FAVICON = BRAND + "deskanion-favicon.svg"  # drawn for 16 px: browser tab
DEFAULT_NAMES = {"", "frappe", "frappe framework"}


def _default(value):
    text = (value or "").strip()
    return text.lower() in DEFAULT_NAMES or "/assets/frappe/" in text


def apply():
    changed = []
    ws = frappe.get_single("Website Settings")
    for field, value in (("app_name", NAME), ("app_logo", MARK), ("splash_image", LOGO), ("favicon", FAVICON)):
        if _default(ws.get(field)):
            ws.set(field, value)
            changed.append(f"Website Settings.{field}")
    if changed:
        ws.flags.ignore_mandatory = True
        ws.save()
    if _default(frappe.db.get_single_value("System Settings", "app_name")):
        frappe.db.set_single_value("System Settings", "app_name", NAME)
        changed.append("System Settings.app_name")
    if _default(frappe.db.get_single_value("Navbar Settings", "app_logo")):
        frappe.db.set_single_value("Navbar Settings", "app_logo", MARK)
        changed.append("Navbar Settings.app_logo")
    if changed:
        frappe.clear_cache()
    return changed
