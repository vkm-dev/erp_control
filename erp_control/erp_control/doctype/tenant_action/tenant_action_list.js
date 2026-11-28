// Action log (T-070 step 4).
frappe.listview_settings["Tenant Action"] = {
	add_fields: ["status"],
	get_indicator(doc) {
		const map = { queued: [__("Waiting"), "gray"], running: [__("Running"), "orange"], done: [__("Done"), "green"], failed: [__("Failed"), "red"] };
		const [words, colour] = map[doc.status] || [doc.status, "gray"];
		return [words, colour, "status,=," + doc.status];
	},
};
