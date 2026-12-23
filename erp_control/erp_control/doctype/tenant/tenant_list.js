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

function tenant_list_tab(listview) {
	// The tab that matches the filters now on the list (also after using the filter boxes directly).
	const f = listview.filter_area ? listview.filter_area.get() : [];
	const status = f.find((x) => x[1] === "status" && x[2] === "=");
	if (f.some((x) => x[1] === "last_error")) return "problem";
	return status && f.length === 1 ? status[3] : !f.length ? "all" : "";
}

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
	onload(listview) {
		if (listview.$dk_tabs) return;
		listview.$dk_tabs = $(`<div class="dk-list-tabs" role="group" aria-label="${frappe.utils.escape_html(__("Show clients"))}">
			${LIST_TABS.map(([key, label]) => `<button type="button" class="btn btn-default btn-sm dk-list-tab" data-tab="${key}">${frappe.utils.escape_html(label)}</button>`).join("")}
		</div>`).prependTo(listview.$frappe_list);
		listview.$dk_tabs.on("click", ".dk-list-tab", async (e) => {
			const tab = LIST_TABS.find((t) => t[0] === e.currentTarget.dataset.tab);
			await listview.filter_area.clear(false);
			if (tab[2]) await listview.filter_area.add(tab[2]);
			else listview.refresh();
		});
	},
	refresh(listview) {
		if (!listview.$dk_tabs) return;
		const on = tenant_list_tab(listview);
		listview.$dk_tabs.find(".dk-list-tab").each((_, b) => {
			const active = b.dataset.tab === on;
			$(b).toggleClass("active", active).attr("aria-pressed", active ? "true" : "false");
		});
	},
};
