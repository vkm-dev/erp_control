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
	},
});
