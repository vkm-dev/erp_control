"""Sent to the browser at sign-in (2026-12-23): plain feature names for panel screens (public/js/panel_words.js),
and how a shop address looks on this server ("NAME.deskanion.com", "stg-NAME.deskanion.com" on staging) for
the client page's hint."""

import frappe


def boot_session(bootinfo):
    from erp_control import rules

    bootinfo.erp_panel_features = {key: spec[0] for key, spec in rules.FEATURES.items()}
    try:
        from erp_control.erp_control.doctype.tenant.tenant import shop_site

        bootinfo.erp_panel_site_pattern = shop_site("NAME")
    except Exception:  # no Settings yet (fresh install): the page keeps its saved hint
        bootinfo.erp_panel_site_pattern = None
    # "New update ready" bar (erp_core/public/js/update_notice.js) asks this panel's own copy of the check.
    bootinfo.dk_update_method = "erp_control.boot.build_version"


@frappe.whitelist(methods=["GET"])
def build_version():
    """Same answer as erp_core.ui_assets.build_version (erp_core is not installed on the panel, so its
    method cannot be called here): the assets.json time; a new value means a new release is installed."""
    import os

    try:
        return str(os.path.getmtime(os.path.join(frappe.local.sites_path, "assets", "assets.json")))
    except OSError:
        return None
