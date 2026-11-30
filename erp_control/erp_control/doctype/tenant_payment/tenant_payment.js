// T-077: fill in what the shop's plan asks for (months × price, plus the one-time setup charge on
// the first payment), or its special price (first year / later years). The owner can still type what was really received.
function fill_due(frm) {
	if (!frm.doc.tenant || frm.doc.docstatus !== 0) return;
	// Only the latest answer counts: a slow reply for an older Months value must not overwrite the amount.
	const ask = (frm.__due_ask = (frm.__due_ask || 0) + 1);
	frappe.xcall("erp_control.billing.amount_due", { tenant: frm.doc.tenant, months: frm.doc.months || 1 }).then((r) => {
		if (ask !== frm.__due_ask) return;
		frm.set_value("amount_due", r.amount);
		frm.set_value("setup_charge", r.setup_charge);
		frm.set_value("special_price", r.special);
		if (!frm.doc.amount || frm.__auto_amount === frm.doc.amount) {
			frm.set_value("amount", r.amount);
			frm.__auto_amount = r.amount;
		}
	});
}

frappe.ui.form.on("Tenant Payment", {
	tenant: fill_due,
	months: fill_due,
	onload(frm) { if (frm.is_new()) fill_due(frm); },
});
