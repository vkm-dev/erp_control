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
		show_due(frm);
	});
}

// 2026-12-23 (Gemini panel review): one plain line instead of three grey boxes: what the plan asks for and
// how it is made up, e.g. "Due by the plan: ₹2,500 setup + 1 × ₹299 = ₹2,799", and how what was received
// differs from it. Only the stored amounts are shown (worked out in tp_paise, no rounding of its own).
const tp_paise = (v) => Math.round(flt(v) * 100);
function due_words(doc) {
	const inr = (p) => format_currency(p / 100, "INR");
	const due = tp_paise(doc.amount_due), setup = tp_paise(doc.setup_charge), months = cint(doc.months) || 0;
	if (!due) return "";
	let line;
	if (doc.special_price) {
		line = __("Due by the special price: {0}.", [inr(due)]);
	} else if (months > 0 && (due - setup) % months === 0) {
		const each = (due - setup) / months;
		line = setup
			? __("Due by the plan: {0} setup + {1} × {2} = {3}.", [inr(setup), months, inr(each), inr(due)])
			: __("Due by the plan: {0} × {1} = {2}.", [months, inr(each), inr(due)]);
	} else {
		line = __("Due by the plan: {0}.", [inr(due)]);
	}
	const got = tp_paise(doc.amount);
	if (got && got !== due) {
		line += " " + (got > due ? __("Received {0}: {1} more.", [inr(got), inr(got - due)]) : __("Received {0}: {1} less.", [inr(got), inr(due - got)]));
	}
	return line;
}
function show_due(frm) {
	const words = due_words(frm.doc);
	frm.dashboard.clear_headline();
	if (words) frm.dashboard.set_headline(frappe.utils.escape_html(words), "blue");
	// The line says it all: the three read-only boxes stay stored but are not shown twice.
	for (const f of ["amount_due", "setup_charge", "special_price"]) frm.toggle_display(f, !words);
}

frappe.ui.form.on("Tenant Payment", {
	tenant: fill_due,
	months: fill_due,
	amount: show_due,
	onload(frm) { if (frm.is_new()) fill_due(frm); },
	refresh: show_due,
});
