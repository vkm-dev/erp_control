// Plans list (2026-12-23, owner: modern look): monthly price, setup charge and staff limit side by side,
// so two plans at the same price can be told apart; 0 staff users reads "No limit".
frappe.listview_settings["Tenant Plan"] = {
	hide_name_column: true, // the plan name is the first column (title_field)
	formatters: {
		max_users: (value) => (cint(value) ? String(cint(value)) : __("No limit")),
	},
};
