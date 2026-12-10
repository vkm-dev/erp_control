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


# ?v=<file time> so a changed sign-in look is seen without a hard refresh (browsers cache /assets 12 h).
def _login_asset(path):
    import os

    try:
        rel = path.split("/assets/erp_control/", 1)[1]
        return f"{path}?v={int(os.path.getmtime(os.path.join(os.path.dirname(__file__), 'public', rel)))}"
    except OSError:
        return path


# Sign-in page look and words (2026-12-10), scoped to /login.
web_include_css = [_login_asset("/assets/erp_control/css/login.css")]
web_include_js = [_login_asset("/assets/erp_control/js/login_page.js")]
