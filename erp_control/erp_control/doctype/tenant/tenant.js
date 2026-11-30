// Client page (T-070 step 4). Every button asks the operations engine (erp_control/ops.py) for a
// queued, logged action; nothing here changes a shop directly. Plain words; confirm before risky steps.

const SHOP_STATUS = {
	trial: [__("Free trial"), "blue"],
	active: [__("Paid"), "green"],
	grace: [__("Payment due"), "orange"],
	paused: [__("Paused"), "red"],
	closed: [__("Closed"), "gray"],
};

const SHOP_ACTIONS = {
	create: {
		label: __("Create shop"),
		ask: __("Create the shop at <b>{0}</b>? It takes a few minutes. Only the Owner sign-in is made; at the end the owner gets an email with a link to set the password. The owner adds staff in the shop."),
	},
	apply: { label: __("Send changes to shop") },
	health: { label: __("Check health") },
	backup: { label: __("Back up now") },
	pause: {
		label: __("Pause shop"),
		ask: __("Pause <b>{0}</b>? Staff will not be able to sign in until you resume it. No data is deleted."),
		warn: true,
	},
	resume: { label: __("Resume shop"), ask: __("Resume <b>{0}</b>? Staff can sign in again.") },
	admin_password: {
		label: __("Make new Administrator password"),
		ask: __("Make a new Administrator password for <b>{0}</b>? The old one stops working. Use this if the password was lost or shared."),
	},
	owner_link: {
		label: __("Send set-password link again"),
		ask: __("Email the owner of <b>{0}</b> a new set-password link? Older links stop working."),
	},
	owner_password: {
		label: __("Make new Owner password"),
		ask: __("Make a new Owner password for <b>{0}</b>? The old one stops working and the owner is signed out. Use this only when the email does not arrive; you will see the password once, to give on a call."),
		warn: true,
	},
	close: {
		label: __("Close shop"),
		ask: __("Close <b>{0}</b>? Use this when the client leaves. Staff cannot sign in. Data is kept; deleting a shop is a separate manual step."),
		warn: true,
	},
};

const ACTION_WORDS = {
	create: __("Create shop"), apply: __("Send changes"), pause: __("Pause"), resume: __("Resume"),
	close: __("Close"), health: __("Health check"), backup: __("Backup"), payment: __("Payment"),
	signup: __("Sign-up"), logins: __("Sign-in details"), reminder: __("Reminder"), billing: __("Billing"),
	admin_password: __("New Administrator password"), owner_link: __("Set-password link"),
	owner_password: __("New Owner password"),
};

frappe.ui.form.on("Tenant", {
	refresh(frm) {
		clearTimeout(frm.erp_poll);
		const [words, colour] = SHOP_STATUS[frm.doc.status] || [frm.doc.status, "gray"];
		frm.page.set_indicator(frm.doc.provisioned || frm.is_new() ? words : __("Not created yet"), frm.doc.provisioned ? colour : "gray");
		if (frm.is_new()) {
			frm.set_intro(__("Fill in the shop, owner and plan, then save. After saving, press <b>Create shop</b>."), "blue");
			return;
		}
		load_panel(frm);
	},

	after_save(frm) {
		if (!frm.doc.provisioned) return;
		frappe.confirm(__("Saved here. Send these changes to the shop now?"), () => run_action(frm, "apply"));
	},
});

function load_panel(frm) {
	frappe.call({ method: "erp_control.ops.panel_state", args: { tenant: frm.doc.name } }).then((r) => {
		const state = r.message || {};
		const was_open = frm.erp_open;
		frm.erp_open = state.open ? state.open.name : null;
		if (was_open && !frm.erp_open) {
			// The action just finished: show its result and the new status and health.
			const done = (state.recent || []).find((a) => a.name === was_open);
			if (done) {
				// The message can hold a shop's bench output (failures): shown as text, never as HTML.
				frappe.show_alert({ message: frappe.utils.escape_html(done.message || done.status), indicator: done.status === "done" ? "green" : "red" }, 10);
			}
			frm.reload_doc();
			return;
		}
		draw_panel(frm, state);
		if (state.open) frm.erp_poll = setTimeout(() => frm.doc && load_panel(frm), 4000);
	});
}

function draw_panel(frm, state) {
	frm.clear_custom_buttons();
	const doc = frm.doc;

	// A banner only when the user should notice or act; finished actions show a short pop-up when
	// they end and stay in History.
	if (state.open) {
		frm.set_intro(__("{0} is {1}. This page updates by itself.", [ACTION_WORDS[state.open.action], state.open.status === "queued" ? __("waiting to start") : __("running")]), "orange");
	} else if (doc.provisioned && doc.needs_apply && doc.status !== "closed") {
		frm.set_intro(__("Saved here, not yet sent to the shop. Use <b>Shop → Send changes to shop</b>, or it is sent tonight."), "orange");
	} else if (doc.last_error) {
		frm.set_intro(__("Problem: {0}. Fix the cause and try the action again.", [frappe.utils.escape_html(doc.last_error)]), "red");
	} else {
		frm.set_intro("");
	}

	if (!state.open) {
		const group = __("Shop");
		const can = (action) => {
			if (action === "create") return !doc.provisioned;
			if (!doc.provisioned) return false;
			if (doc.status === "closed") return ["health", "backup", "resume", "admin_password"].includes(action);
			if (action === "pause") return doc.status !== "paused";
			if (action === "resume") return doc.status === "paused";
			return true;
		};
		if (can("create")) {
			frm.add_custom_button(SHOP_ACTIONS.create.label, () => run_action(frm, "create")).addClass("btn-primary");
		}
		for (const action of ["apply", "health", "backup", "resume", "pause", "close"]) {
			if (can(action)) frm.add_custom_button(SHOP_ACTIONS[action].label, () => run_action(frm, action), group);
		}
	}

	if (doc.provisioned) {
		const group = __("Administrator");
		if (state.has_admin_password) frm.add_custom_button(__("Show password"), () => show_admin_password(frm), group);
		if (!state.open) {
			frm.add_custom_button(SHOP_ACTIONS.admin_password.label, () => run_action(frm, "admin_password"), group);
		}
	}

	if (doc.provisioned && doc.status !== "closed") {
		const group = __("Owner sign-in");
		if (state.has_owner_password) {
			frm.add_custom_button(__("Show new Owner password (once)"), () => show_owner_password(frm), group);
		}
		if (!state.open) {
			frm.add_custom_button(SHOP_ACTIONS.owner_link.label, () => run_action(frm, "owner_link"), group);
			frm.add_custom_button(SHOP_ACTIONS.owner_password.label, () => run_action(frm, "owner_password"), group);
		}
	}

	if (state.has_logins) {
		const group = __("Sign-in details");
		frm.add_custom_button(__("Show"), () => show_logins(frm), group);
		frm.add_custom_button(__("Forget (after handing over)"), () => forget_logins(frm), group);
	}
	if (doc.provisioned && doc.status !== "closed") {
		frm.add_custom_button(__("Record payment"), () => frappe.new_doc("Tenant Payment", { tenant: doc.name }));
	}
	if (doc.provisioned) {
		frm.add_custom_button(__("Open shop"), () => window.open(shop_url(doc), "_blank", "noopener"));
	}
	if (!frm.is_new() && doc.status !== "closed") {
		// T-077: a special price for this one shop (also before Create shop).
		frm.add_custom_button(__("Special price"), () => special_price(frm));
	}
}

// T-077: choose the plan, type the final price for year 1 (setup included) and for each later
// year; the normal prices and the discount % are worked out here (the server keeps the summary).
async function special_price(frm) {
	const doc = frm.doc;
	const esc = frappe.utils.escape_html;
	const rs = (v) => format_currency(v, "INR", 0);
	const plans = {};
	const plan_prices = async (plan) => {
		if (!plan) return null;
		if (!plans[plan]) plans[plan] = await frappe.db.get_value("Tenant Plan", plan, ["price_month", "setup_charge"]).then((r) => r.message || {});
		const p = plans[plan], price = flt(p.price_month), setup = flt(p.setup_charge);
		return { price, setup, first: setup + price * 12, later: price * 12 };
	};
	const pct = (normal, final) => (normal ? Math.round(((normal - final) * 1000) / normal) / 10 : 0);
	const d = new frappe.ui.Dialog({
		title: __("Special price for {0}", [esc(doc.shop_name)]),
		fields: [
			{ fieldname: "plan", fieldtype: "Link", options: "Tenant Plan", label: __("Plan"), reqd: 1, default: doc.plan,
				get_query: () => ({ filters: { enabled: 1 } }), onchange: () => draw() },
			{ fieldname: "normal", fieldtype: "HTML" },
			{ fieldname: "first_year", fieldtype: "Currency", label: __("First year: final price, setup included (₹)"),
				default: doc.special_first_year || null, onchange: () => draw() },
			{ fieldname: "later_year", fieldtype: "Currency", label: __("Each later year: final price (₹)"),
				default: doc.special_later_year || null, onchange: () => draw() },
			{ fieldname: "result", fieldtype: "HTML" },
			{ fieldname: "note", fieldtype: "Small Text", label: __("Why (what was agreed with the shop)"), default: doc.special_note || "" },
		],
		primary_action_label: __("Save special price"),
		primary_action: (v) => save(v.plan, v.first_year, v.later_year, v.note),
	});
	if (doc.special_first_year) {
		d.set_secondary_action_label(__("Back to the plan's normal price"));
		d.set_secondary_action(() => frappe.confirm(__("Remove the special price? Payments from now on use the plan's normal price."),
			() => save(d.get_value("plan"), "", "", "")));
	}
	async function draw() {
		const p = await plan_prices(d.get_value("plan"));
		if (!p) return;
		d.fields_dict.normal.$wrapper.html(`<div class="text-muted small" style="margin:-4px 0 12px">
			${__("Normal price on this plan: first year {0} (setup {1} + 12 × {2}), each later year {3}.", [rs(p.first), rs(p.setup), rs(p.price), rs(p.later)])}</div>`);
		const f = flt(d.get_value("first_year")), l = flt(d.get_value("later_year"));
		const line = (label, final, normal) => {
			if (!final) return "";
			const off = pct(normal, final);
			const words = off >= 0 ? __("{0}% off", [off]) : __("{0}% above the normal price", [-off]);
			return `<div><b>${label}: ${rs(final)}</b> ${__("instead of")} ${rs(normal)} → <b>${words}</b> · ${__("about {0} a month", [rs(final / 12)])}</div>`;
		};
		d.fields_dict.result.$wrapper.html(f || l ? `<div style="margin:-4px 0 12px">${line(__("First year"), f, p.first)}${line(__("Each later year"), l, p.later)}</div>` : "");
	}
	function save(plan, first_year, later_year, note) {
		frappe.call({ method: "erp_control.billing.set_special_price", freeze: true,
			args: { tenant: doc.name, plan, first_year: first_year || "", later_year: later_year || "", note: note || "" },
			callback: (r) => {
				d.hide();
				frappe.show_alert({ indicator: "green", message: r.message.summary ? esc(r.message.summary) : __("Back to the plan's normal price.") });
				frm.reload_doc();
			} });
	}
	d.show();
	draw();
}

function shop_url(doc) {
	if (doc.site_name.endsWith(".localhost")) return `http://${doc.site_name}:${window.location.port || 80}`;
	return `https://${doc.site_name}`;
}

function run_action(frm, action) {
	if (frm.is_dirty()) {
		frappe.msgprint(__("Save your changes first."));
		return;
	}
	const spec = SHOP_ACTIONS[action];
	const go = () =>
		frappe.call({
			method: "erp_control.ops.queue_action",
			type: "POST",
			args: { tenant: frm.doc.name, action },
			freeze: true,
		}).then(() => {
			frappe.show_alert({ message: __("{0}: asked. It runs in the background.", [spec.label]), indicator: "blue" });
			load_panel(frm);
		});
	if (!spec.ask) return go();
	const text = spec.ask.replace("{0}", frappe.utils.escape_html(action === "create" ? frm.doc.site_name : frm.doc.shop_name));
	if (spec.warn) frappe.warn(spec.label + "?", text, go, spec.label, false);
	else frappe.confirm(text, go);
}

function show_logins(frm) {
	frappe.call({ method: "erp_control.ops.show_logins", type: "POST", args: { tenant: frm.doc.name } }).then((r) => {
		const text = (r.message || []).join("\n");
		const d = new frappe.ui.Dialog({
			title: __("First sign-in details"),
			fields: [
				{ fieldtype: "HTML", options: `<p class="text-muted">${__("Give these to the shop owner in person or on a call. Each person changes the password at first sign-in. This viewing is logged.")}</p><pre style="white-space:pre-wrap">${frappe.utils.escape_html(text)}</pre>` },
			],
			primary_action_label: __("Copy"),
			primary_action() {
				frappe.utils.copy_to_clipboard(text);
			},
		});
		d.show();
	});
}

function show_admin_password(frm) {
	frappe.call({ method: "erp_control.ops.show_admin_password", type: "POST", args: { tenant: frm.doc.name } }).then((r) => {
		const text = r.message || "";
		const d = new frappe.ui.Dialog({
			title: __("Administrator password"),
			fields: [
				{ fieldtype: "HTML", options: `<p class="text-muted">${__("For your own support work only. Never give it to the shop: the owner uses the Owner sign-in. This viewing is logged.")}</p><p>${__("User")}: <b>Administrator</b></p><pre style="white-space:pre-wrap">${frappe.utils.escape_html(text)}</pre>` },
			],
			primary_action_label: __("Copy"),
			primary_action() {
				frappe.utils.copy_to_clipboard(text);
			},
		});
		d.show();
	});
}

function show_owner_password(frm) {
	frappe.call({ method: "erp_control.ops.show_owner_password", type: "POST", args: { tenant: frm.doc.name } }).then((r) => {
		const text = r.message || "";
		const d = new frappe.ui.Dialog({
			title: __("New Owner password"),
			fields: [
				{ fieldtype: "HTML", options: `<p class="text-muted">${__("Shown only this once: it is now removed from the panel. Read it to the owner on a call (never by email or WhatsApp) and ask them to change it after signing in. This viewing is logged.")}</p><p>${__("Sign-in")}: <b>${frappe.utils.escape_html(frm.doc.owner_email || "")}</b></p><pre style="white-space:pre-wrap">${frappe.utils.escape_html(text)}</pre>` },
			],
			primary_action_label: __("Copy"),
			primary_action() {
				frappe.utils.copy_to_clipboard(text);
			},
		});
		d.show();
		load_panel(frm);
	});
}

function forget_logins(frm) {
	frappe.confirm(__("Forget the first sign-in details? Do this only after the owner has them. They cannot be shown again; the owner can still reset passwords in the shop."), () =>
		frappe.call({ method: "erp_control.ops.forget_logins", type: "POST", args: { tenant: frm.doc.name } }).then(() => {
			frappe.show_alert({ message: __("Sign-in details forgotten."), indicator: "green" });
			load_panel(frm);
		})
	);
}
