app_name = "erp_control"
app_title = "Shops"
app_publisher = "Deskanion ERP"
app_description = "Control plane: manage client shops (ADR-053)"
app_email = "development@example.invalid"
app_license = "Unspecified; pending qualified review"
required_apps = ["frappe"]

# Admin site home (T-070 step 4): the "Shops" workspace, shown only to System Managers.
app_home = "/desk/shops"
add_to_apps_screen = [
	{
		"name": app_name,
		"logo": "/assets/erp_control/images/brand/deskanion-icon.svg",
		"title": "Shops",
		"route": app_home,
		"has_permission": "erp_control.ops.can_open_panel",
	}
]

# Starting data: a "Free trial" plan when the panel has none, so a shop can be made at once.
after_install = "erp_control.setup.seed"
after_migrate = ["erp_control.setup.seed"]

# Billing and expiry (T-070 step 5): nightly status check and reminders.
scheduler_events = {"daily": ["erp_control.billing.daily"]}

update_website_context = ["erp_control.login_page.update_website_context"]


# Deskanion UI kit (2026-12-11): the panel uses the SAME shared files as the shops, from erp_core's assets
# (erp_core is in every image; erp_core/ui_assets.py). panel.css holds only the panel's own screens.
def _panel_asset(path):
    import os

    try:
        rel = path.split("/assets/erp_control/", 1)[1]
        return f"{path}?v={int(os.path.getmtime(os.path.join(os.path.dirname(__file__), 'public', rel)))}"
    except OSError:
        return path


try:
    from erp_core import ui_assets as _ui

    _core_css, _core_web_js = _ui.url(_ui.CSS), _ui.url(_ui.WEB_JS)
    _core_guide_js = _ui.url("/assets/erp_core/js/guide_page.js")  # Developer guide page (2026-12-15)
    _core_loader_js = _ui.url(_ui.LOADER_JS)  # the animated D while a screen opens (2026-12-22)
    _core_update_js = _ui.url(_ui.UPDATE_JS)  # "New update ready" bar during a deploy (2026-12-23)
    _has_core = True
except ImportError:  # erp_core missing from the bench: the panel still works, in Frappe's plain look
    _core_css, _core_web_js = "/assets/erp_core/css/deskanion.css", "/assets/erp_core/js/deskanion_web.js"
    _core_guide_js = "/assets/erp_core/js/guide_page.js"
    _core_loader_js = "/assets/erp_core/js/page_loader.js"
    _core_update_js = "/assets/erp_core/js/update_notice.js"
    _has_core = False

app_include_css = [_core_css, _panel_asset("/assets/erp_control/css/panel.css")]
app_include_js = [_core_loader_js, _core_guide_js, _core_update_js,  # shared loader and guide builder (erp_core is in every image, not installed here)
                  _panel_asset("/assets/erp_control/js/panel_words.js"),  # plain words for stored values (2026-12-23)
                  _panel_asset("/assets/erp_control/js/panel_home.js"),  # Shops home: Add client, count colours (2026-12-23)
                  _panel_asset("/assets/erp_control/js/panel_tabs.js")]  # tabs above Clients / Payments / Action log
boot_session = "erp_control.boot.boot_session"
web_include_css = [_core_css]
web_include_js = [_core_web_js]

# Deskanion emails (2026-12-11): the panel's emails use the same templates and words as the shops, from
# erp_core (erp_core/email_layout.py). template_apps lets the panel read erp_core's templates/emails/ even
# though erp_core is not installed here; list every app installed on the admin site, ours first.
template_apps = ["erp_control", "erp_core", "frappe"]
jinja = {"methods": ["erp_control.emails.dk_password_reset_email", "erp_control.emails.dk_sign_in_link_email"]}
# "Forgot password" subject "Set a new password for Deskanion" (erp_core/user_mail.py). Frappe imports this
# class directly (no installed-app check, unlike jinja methods), so the panel uses erp_core's class as is.
# Only when erp_core is there: a missing class would stop every User from loading.
override_doctype_class = {"User": "erp_core.user_mail.DeskanionUser"} if _has_core else {}
