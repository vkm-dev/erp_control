// Copyright (c) 2026, Deskanion ERP and contributors
// For license information, please see license.txt

// 2026-12-23 (Gemini panel review): the Features table shows plain names ("Offline cash and UPI bills"),
// not "offline_bills". Names: erp_control.rules.FEATURES via public/js/panel_words.js.
const PLAN_WORDS = window.erp_panel || { ACTION: {}, RESULT: {}, NUMBER_STYLE: {}, PAUSED_REASON: {}, features: () => ({}),
	options: (w, blank) => (blank ? [{ value: "", label: "" }] : []).concat(Object.entries(w).map(([value, label]) => ({ value, label }))),
	word: (w, v) => (v && w[v]) || v || "" }; // words file missing: stored values show as they are, nothing breaks
frappe.ui.form.on("Tenant Plan", {
	refresh(frm) {
		const grid = frm.fields_dict.features && frm.fields_dict.features.grid;
		if (grid) grid.update_docfield_property("feature", "options", PLAN_WORDS.options(PLAN_WORDS.features()));
		plan_price_line(frm);
		feature_switches(frm);
	},
	price_month: plan_price_line,
	setup_charge: plan_price_line,
	is_trial_plan: plan_price_line,
});

// 2026-12-23 (owner: modern look): what a shop pays on this plan, worked out as you type, so a quote needs
// no sums — "First year ₹6,088 (setup ₹2,500 + 12 × ₹299) · Each later year ₹3,588". Same sums as the
// Special price box on the client page (12 months a year; the setup charge only in the first year).
function plan_price_line(frm) {
	const doc = frm.doc;
	const rs = (v) => format_currency(v || 0, "INR", 0);
	const month = flt(doc.price_month), setup = flt(doc.setup_charge);
	if (doc.is_trial_plan || (!month && !setup)) {
		frm.dashboard.set_headline(__("Free: no charge on this plan."));
		return;
	}
	frm.dashboard.set_headline(__("First year {0} (setup {1} + 12 × {2}) · Each later year {3}",
		[rs(setup + 12 * month), rs(setup), rs(month), rs(12 * month)]));
}

// 2026-12-23 (owner: modern look): the 7 features as one list of on/off switches with their plain names,
// in place of the table with Add row (a feature could be added twice or forgotten). A switch writes the
// same Features rows as before (feature + On); a feature with no row is off (rules.resolve_features).
function feature_switches(frm) {
	const sec = frm.fields_dict.sec_features;
	const names = PLAN_WORDS.features();
	if (!sec || !Object.keys(names).length) return; // words missing: keep Frappe's table
	$(sec.wrapper).find(".dk-feature-list").remove();
	// Hidden with a class: hiding the field the Frappe way would hide the whole section (its only field).
	$(frm.fields_dict.features.wrapper).addClass("dk-replaced");
	const esc = frappe.utils.escape_html;
	const rows = () => frm.doc.features || [];
	const on = (key) => rows().some((r) => r.feature === key && r.enabled);
	const locked = !frm.perm[0] || !frm.perm[0].write;
	const $list = $(`<div class="dk-feature-list">${Object.entries(names).map(([key, label]) => `
		<label class="dk-feature">
			<input type="checkbox" class="dk-switch" data-feature="${esc(key)}" ${on(key) ? "checked" : ""} ${locked ? "disabled" : ""}>
			<span>${esc(label)}</span>
		</label>`).join("")}</div>`);
	$list.on("change", "input[data-feature]", (e) => {
		const key = e.currentTarget.dataset.feature, value = e.currentTarget.checked ? 1 : 0;
		const row = rows().find((r) => r.feature === key);
		if (row) frappe.model.set_value(row.doctype, row.name, "enabled", value);
		else if (value) { frm.add_child("features", { feature: key, enabled: 1 }); frm.dirty(); }
		frm.refresh_field("features");
	});
	$list.insertBefore($(sec.wrapper).children(".section-body").first());
}
