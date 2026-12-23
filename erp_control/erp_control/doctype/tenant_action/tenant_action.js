// Copyright (c) 2026, Deskanion ERP and contributors
// For license information, please see license.txt

// 2026-12-23 (Gemini panel review): an Action log entry is written only by the operations engine and
// never edited, so its page has no Save button (it showed one, and pressing it failed).
frappe.ui.form.on("Tenant Action", {
	refresh(frm) {
		if (!frm.is_new()) frm.disable_save();
	},
});
