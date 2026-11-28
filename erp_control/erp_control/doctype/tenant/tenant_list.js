// Client list (T-070 step 4): status in plain words, shops not yet created shown apart.
const LIST_STATUS = {
	trial: [__("Free trial"), "blue"],
	active: [__("Paid"), "green"],
	grace: [__("Payment due"), "orange"],
	paused: [__("Paused"), "red"],
	closed: [__("Closed"), "gray"],
};

frappe.listview_settings["Tenant"] = {
	add_fields: ["status", "provisioned", "trial_ends", "paid_until"],
	get_indicator(doc) {
		if (!doc.provisioned) return [__("Not created yet"), "gray", "provisioned,=,0"];
		const [words, colour] = LIST_STATUS[doc.status] || [doc.status, "gray"];
		return [words, colour, "status,=," + doc.status];
	},
};
