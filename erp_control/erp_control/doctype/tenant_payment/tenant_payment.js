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
// 2026-12-23 (owner: modern look): the same sums as a small summary row — Setup · Plan × months · Due ·
// Received — green when what came in matches, orange with "₹1 more / less" when it differs. due_words
// stays the plain sentence (screen readers, and the row's title on hover).
function due_parts(doc) {
	const inr = (p) => format_currency(p / 100, "INR");
	const due = tp_paise(doc.amount_due), setup = tp_paise(doc.setup_charge), months = cint(doc.months) || 0;
	if (!due) return null;
	const parts = [];
	if (doc.special_price) parts.push([__("Special price"), inr(due - setup)]);
	else if (months > 0 && (due - setup) % months === 0) parts.push([__("Plan"), `${months} × ${inr((due - setup) / months)}`]);
	if (setup) parts.unshift([__("Setup"), inr(setup)]);
	parts.push([__("Due"), inr(due)]);
	const got = tp_paise(doc.amount);
	let tone = "blue";
	if (got) {
		parts.push([__("Received"), inr(got)]);
		if (got === due) tone = "green";
		else {
			tone = "orange";
			parts.push([got > due ? __("More") : __("Less"), inr(Math.abs(got - due))]);
		}
	}
	return { parts, tone };
}
function show_due(frm) {
	const words = due_words(frm.doc);
	const card = due_parts(frm.doc);
	frm.dashboard.clear_headline();
	if (card) {
		const esc = frappe.utils.escape_html;
		frm.dashboard.set_headline(`<div class="dk-due" title="${esc(words)}"><span class="sr-only">${esc(words)}</span>${card.parts
			.map(([label, value]) => `<span class="dk-due-item" aria-hidden="true"><span class="dk-due-label">${esc(label)}</span><b>${esc(value)}</b></span>`).join("")}</div>`, card.tone);
	}
	// The row says it all: the three read-only boxes stay stored but are not shown twice.
	for (const f of ["amount_due", "setup_charge", "special_price"]) frm.toggle_display(f, !card);
}

frappe.ui.form.on("Tenant Payment", {
	tenant: fill_due,
	months: fill_due,
	amount: show_due,
	onload(frm) { if (frm.is_new()) fill_due(frm); },
	refresh(frm) {
		show_due(frm);
		// Wording rule: never a bare "Cancel". Frappe draws its button before this runs;
		// set it again only when it is there (submitted and allowed to cancel).
		if (frm.doc.docstatus === 1 && frm.perm?.[0]?.cancel && !frm.page.btn_secondary.hasClass("hide")) {
			frm.page.set_secondary_action(__("Cancel payment"), function () { frm.savecancel(this); });
		}
	},
});
