// Payments list (2026-12-23, Gemini panel review): each row shows the shop, the amount, the date, how it
// was paid and the UPI / bank reference; the main button says "Record payment" (was "Add Tenant Payment").
function tenant_payment_button(listview) {
	if (!listview.can_create || frappe.boot.read_only) return;
	listview.page.set_primary_action({ label: __("Record payment"), short_label: __("Record") }, () => listview.make_new_doc(), "plus");
}

// 2026-12-23 (owner: modern look): tabs All · Draft · Submitted · Cancelled (public/js/panel_tabs.js); a draft
// payment does not move Paid until yet, so it is worth finding at a glance.
const PAYMENT_TABS = [
	["all", __("All"), null],
	["draft", __("Draft"), [["Tenant Payment", "docstatus", "=", 0]]],
	["submitted", __("Submitted"), [["Tenant Payment", "docstatus", "=", 1]]],
	["cancelled", __("Cancelled"), [["Tenant Payment", "docstatus", "=", 2]]],
];

frappe.listview_settings["Tenant Payment"] = {
	hide_name_column: true,
	add_fields: ["months"],
	formatters: {
		// "₹ 897.00 · 3 months": what the money covered, without a column of its own.
		amount: (value, df, doc) => {
			const money = format_currency(value, "INR");
			const m = cint(doc.months);
			return m ? `${money} <span class="text-muted">· ${m === 1 ? __("1 month") : __("{0} months", [m])}</span>` : money;
		},
	},
	onload(listview) {
		tenant_payment_button(listview);
		window.dk_list_tabs && dk_list_tabs.add(listview, PAYMENT_TABS, __("Show payments"));
	},
	refresh(listview) {
		tenant_payment_button(listview);
		window.dk_list_tabs && dk_list_tabs.refresh(listview, PAYMENT_TABS);
	},
};
