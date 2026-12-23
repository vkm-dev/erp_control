// Copyright (c) 2026, Deskanion ERP and contributors
// For license information, please see license.txt

// 2026-12-23 (Gemini panel review): an Action log entry is written only by the operations engine and
// never edited, so its page has no Save button (it showed one, and pressing it failed). Action and
// Result show in plain words (public/js/panel_words.js), not "owner_password" / "done".
const TA_WORDS = window.erp_panel || { ACTION: {}, RESULT: {}, NUMBER_STYLE: {}, PAUSED_REASON: {}, features: () => ({}),
	options: (w, blank) => (blank ? [{ value: "", label: "" }] : []).concat(Object.entries(w).map(([value, label]) => ({ value, label }))),
	word: (w, v) => (v && w[v]) || v || "" }; // words file missing: stored values show as they are, nothing breaks
frappe.ui.form.on("Tenant Action", {
	refresh(frm) {
		if (!frm.is_new()) frm.disable_save();
		frm.set_df_property("action", "options", TA_WORDS.options(TA_WORDS.ACTION));
		frm.set_df_property("status", "options", TA_WORDS.options(TA_WORDS.RESULT));
	},
});
