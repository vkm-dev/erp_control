// Payments list (2026-12-23, Gemini panel review): each row shows the shop, the amount, the date, how it
// was paid and the UPI / bank reference; the main button says "Record payment" (was "Add Tenant Payment").
function tenant_payment_button(listview) {
	if (!listview.can_create || frappe.boot.read_only) return;
	listview.page.set_primary_action({ label: __("Record payment"), short_label: __("Record") }, () => listview.make_new_doc(), "plus");
}

frappe.listview_settings["Tenant Payment"] = {
	hide_name_column: true,
	onload: tenant_payment_button,
	refresh: tenant_payment_button,
};
