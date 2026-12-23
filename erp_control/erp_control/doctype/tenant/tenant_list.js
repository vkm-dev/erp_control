// Client list (T-070 step 4): status in plain words, shops not yet created shown apart.
// 2026-12-23 (owner roadmap + Gemini panel review): tabs above the list (All, Free trial, Paid, Payment due,
// Paused, Problem); the Status column adds "Problem" (last action failed) and "Not sent" (changes saved
// here, not yet sent to the shop) and why a shop is paused; the duplicate ID column is gone (the address
// name stays searchable).
const LIST_STATUS = {
	trial: [__("Free trial"), "blue"],
	active: [__("Paid"), "green"],
	grace: [__("Payment due"), "orange"],
	paused: [__("Paused"), "red"],
	closed: [__("Closed"), "gray"],
};
const LIST_TABS = [
	["all", __("All"), null],
	["trial", __("Free trial"), [["Tenant", "status", "=", "trial"]]],
	["active", __("Paid"), [["Tenant", "status", "=", "active"]]],
	["grace", __("Payment due"), [["Tenant", "status", "=", "grace"]]],
	["paused", __("Paused"), [["Tenant", "status", "=", "paused"]]],
	["problem", __("Problem"), [["Tenant", "last_error", "is", "set"]]],
];
const LIST_PAUSED = (window.erp_panel && erp_panel.PAUSED_REASON) || {};

frappe.listview_settings["Tenant"] = {
	add_fields: ["status", "provisioned", "trial_ends", "paid_until", "last_error", "needs_apply", "paused_reason"],
	hide_name_column: true,
	get_indicator(doc) {
		if (!doc.provisioned) return [__("Not created yet"), "gray", "provisioned,=,0"];
		const [words, colour] = LIST_STATUS[doc.status] || [doc.status, "gray"];
		return [words, colour, "status,=," + doc.status];
	},
	formatters: {
		status(value, df, doc) {
			const esc = frappe.utils.escape_html;
			let html = esc((LIST_STATUS[value] || [value])[0] || "");
			if (value === "paused" && doc.paused_reason) html += ` <span class="text-muted">· ${esc(LIST_PAUSED[doc.paused_reason] || doc.paused_reason)}</span>`;
			if (doc.last_error) html += ` <span class="dk-list-flag dk-list-flag--bad" title="${esc(doc.last_error)}">${esc(__("Problem"))}</span>`;
			if (doc.needs_apply && doc.provisioned && value !== "closed") html += ` <span class="dk-list-flag dk-list-flag--warn">${esc(__("Not sent"))}</span>`;
			return html;
		},
	},
	// Underline tabs (public/js/panel_tabs.js, shared with Payments and Action log).
	onload(listview) {
		window.dk_list_tabs && dk_list_tabs.add(listview, LIST_TABS, __("Show clients"));
	},
	refresh(listview) {
		window.dk_list_tabs && dk_list_tabs.refresh(listview, LIST_TABS);
	},
};
