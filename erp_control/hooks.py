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
		"logo": "/assets/frappe/images/frappe-framework-logo.svg",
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
