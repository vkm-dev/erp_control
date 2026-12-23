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
	owner_sign_in: {
		label: __("Change Owner sign-in email"),
		ask: __("Change the Owner sign-in of <b>{0}</b> to <b>{1}</b>? Do this only when the owner asked for it on a call. The owner is signed out everywhere, keeps the same password and all their records, and gets a set-password link at the new email. It is written in the shop's Who did what."),
		warn: true,
	},
	close: {
		label: __("Close shop"),
		ask: __("Close <b>{0}</b>? Use this when the client leaves. Staff cannot sign in. Data is kept; deleting a shop is a separate manual step."),
		warn: true,
	},
};

// Plain words: public/js/panel_words.js (one list for the whole panel, 2026-12-23).
const ACTION_WORDS = (window.erp_panel && erp_panel.ACTION) || {};

// Plain words where Frappe shows stored names (2026-12-11, UI review): the read-only Status box shows
// "Free trial" (not "trial"), and the History links say "Action log" / "Payments" (not the table names).
const HISTORY_WORDS = { "Tenant Action": __("Action log"), "Tenant Payment": __("Payments") };
function plain_words(frm) {
	frm.set_df_property("status", "options",
		Object.keys(SHOP_STATUS).map((value) => ({ value, label: SHOP_STATUS[value][0] })));
	// 2026-12-23: no raw "slash" / "unpaid" / "offline_bills" on the page.
	const P = window.erp_panel;
	if (P) {
		frm.set_df_property("number_style", "options", P.options(P.NUMBER_STYLE));
		frm.set_df_property("paused_reason", "options", P.options(P.PAUSED_REASON, true));
		const grid = frm.fields_dict.feature_overrides && frm.fields_dict.feature_overrides.grid;
		if (grid) grid.update_docfield_property("feature", "options", P.options(P.features()));
	}
	const relabel = () => Object.entries(HISTORY_WORDS).forEach(([doctype, words]) =>
		frm.$wrapper.find(`.document-link-badge[data-doctype="${doctype}"] .badge-link`).text(words));
	// Frappe draws the History links after the form script runs (and again when the page is reloaded), so
	// relabel each time it draws them; no timer (a 300 ms delay showed the table names on a slow phone).
	const dash = frm.dashboard;
	if (dash && !dash.dk_relabel) {
		const draw = dash.render_links.bind(dash);
		dash.render_links = function (...args) {
			const out = draw(...args);
			relabel();
			return out;
		};
		dash.dk_relabel = true;
	}
	relabel();
}

frappe.ui.form.on("Tenant", {
	refresh(frm) {
		clearTimeout(frm.erp_poll);
		plain_words(frm);
		const [words, colour] = SHOP_STATUS[frm.doc.status] || [frm.doc.status, "gray"];
		frm.page.set_indicator(frm.doc.provisioned || frm.is_new() ? words : __("Not created yet"), frm.doc.provisioned ? colour : "gray");
		draw_summary(frm);
		address_hint(frm);
		if (frm.is_new()) {
			frm.set_intro(__("Fill in the shop, owner and plan, then save. After saving, press <b>Create shop</b>."), "blue");
			return;
		}
		load_panel(frm);
	},

	slug: address_hint,

	after_save(frm) {
		if (!frm.doc.provisioned) return;
		frappe.confirm(__("Saved here. Send these changes to the shop now?"), () => run_action(frm, "apply"));
	},
});

// 2026-12-23: the 4 s check runs only while this shop's page is the one on screen (it went on after
// leaving the page, until the action ended). A failed check (network) says so and tries again in 15 s;
// it used to stop quietly and leave "Running…" on screen.
function panel_on_screen(frm) {
	const route = frappe.get_route();
	return cur_frm === frm && route[0] === "Form" && route[1] === "Tenant" && route[2] === frm.doc.name;
}

function load_panel(frm) {
	const name = frm.doc.name;
	frappe.call({
		method: "erp_control.ops.panel_state", args: { tenant: name },
		error: () => {
			if (!panel_on_screen(frm) || frm.doc.name !== name) return;
			frm.set_intro(__("Could not check the shop's status (connection?). Trying again in 15 seconds."), "orange");
			clearTimeout(frm.erp_poll);
			frm.erp_poll = setTimeout(() => panel_on_screen(frm) && load_panel(frm), 15000);
		},
	}).then((r) => {
		if (!r || !panel_on_screen(frm) || frm.doc.name !== name) return; // left the page meanwhile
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
		clearTimeout(frm.erp_poll);
		if (state.open) frm.erp_poll = setTimeout(() => panel_on_screen(frm) && load_panel(frm), 4000);
	});
}

function progress_words(open) {
	// Plain words, refreshed every 4 s: what it is doing, for how long, and what it is waiting for.
	const what = ACTION_WORDS[open.action] || open.action;
	const secs = open.seconds || 0;
	const time = secs < 60 ? __("{0} s", [secs]) : __("{0} min {1} s", [Math.floor(secs / 60), secs % 60]);
	if (open.status === "queued") {
		const ahead = open.ahead === 0 ? __("next in line")
			: open.ahead ? __("{0} other background jobs ahead", [open.ahead]) : __("waiting for a free worker");
		return __("{0}: waiting to start ({1}) · {2}. This page updates by itself.", [what, ahead, time]);
	}
	const step = open.step ? frappe.utils.escape_html(open.step) + "…" : __("starting");
	return __("{0}: {1} · {2}. Usually under a minute; this page updates by itself.", [what, step, time]);
}

function draw_panel(frm, state) {
	frm.clear_custom_buttons();
	const doc = frm.doc;

	// A banner only when the user should notice or act; finished actions show a short pop-up when
	// they end and stay in History.
	// 2026-12-23: a failed action shows before "not yet sent": a failed Send changes leaves both set,
	// and the red problem was hidden behind the orange note.
	const unsent = doc.provisioned && doc.needs_apply && doc.status !== "closed";
	if (state.open) {
		frm.set_intro(progress_words(state.open), "orange");
	} else if (doc.last_error) {
		frm.set_intro(__("Problem: {0}. Fix the cause and try the action again (details in History → Action log).", [frappe.utils.escape_html(doc.last_error)])
			+ (unsent ? " " + __("These changes are not sent to the shop yet.") : ""), "red");
	} else if (unsent) {
		frm.set_intro(__("Saved here, not yet sent to the shop. Use <b>Shop → Send changes to shop</b>, or it is sent tonight."), "orange");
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
		// 2026-12-23 (owner: modern look): the Shop menu in groups with a line between them — look and check,
		// send, pause/resume, and Close shop last in red.
		if (doc.provisioned) frm.add_custom_button(__("Open shop"), () => window.open(shop_url(doc), "_blank", "noopener"), group);
		for (const action of ["health", "backup"]) {
			if (can(action)) frm.add_custom_button(SHOP_ACTIONS[action].label, () => run_action(frm, action), group);
		}
		if (doc.status !== "closed") frm.add_custom_button(__("Special price"), () => special_price(frm), group);
		const steps = [["apply"], ["resume", "pause"], ["close"]];
		for (const set of steps) {
			const added = set.filter(can).map((action) => frm.add_custom_button(SHOP_ACTIONS[action].label, () => run_action(frm, action), group));
			if (added[0]) added[0].addClass("dk-menu-break");
			if (set[0] === "close" && added[0]) added[0].addClass("dk-menu-danger");
		}
	}

	// 2026-12-11 (UI review): one "Sign-ins" menu for the Administrator, the Owner and the handed-over
	// details, so the header has room for the shop's name (it was cut to "Tenai" under 8 buttons).
	const signins = __("Sign-ins");
	// 2026-12-23 (owner: modern look): three groups under a small heading each — Administrator, Owner,
	// First sign-in details — instead of a long prefix on every line. Labels stay unique (Frappe keeps one
	// item per label in a menu).
	const section = (title, items) => {
		const added = items.filter(([show]) => show).map(([, label, fn]) => frm.add_custom_button(label, fn, signins));
		if (!added[0]) return;
		$(`<div class="dropdown-header dk-menu-head">${frappe.utils.escape_html(title)}</div>`).insertBefore(added[0]);
	};
	const live = doc.provisioned && doc.status !== "closed";
	section(__("Administrator"), [
		[doc.provisioned && state.has_admin_password, __("Show Administrator password"), () => show_admin_password(frm)],
		[doc.provisioned && !state.open, SHOP_ACTIONS.admin_password.label, () => run_action(frm, "admin_password")],
	]);
	section(__("Owner"), [
		[live && state.has_owner_password, __("Show new Owner password (once)"), () => show_owner_password(frm)],
		[live && !state.open, SHOP_ACTIONS.owner_link.label, () => run_action(frm, "owner_link")],
		[live && !state.open, SHOP_ACTIONS.owner_password.label, () => run_action(frm, "owner_password")],
		[live && !state.open, SHOP_ACTIONS.owner_sign_in.label, () => run_action(frm, "owner_sign_in")],
	]);
	section(__("First sign-in details"), [
		[state.has_logins, __("Show sign-in details"), () => show_logins(frm)],
		[state.has_logins, __("Forget sign-in details (after handing over)"), () => forget_logins(frm)],
	]);
	if (doc.provisioned && doc.status !== "closed") {
		frm.add_custom_button(__("Record payment"), () => frappe.new_doc("Tenant Payment", { tenant: doc.name }));
	}
	if (state.open) {
		// While an action runs only these two stay (the others wait for it to end).
		if (doc.provisioned) frm.add_custom_button(__("Open shop"), () => window.open(shop_url(doc), "_blank", "noopener"), __("Shop"));
		// T-077: a special price for this one shop (also before Create shop).
		if (doc.status !== "closed") frm.add_custom_button(__("Special price"), () => special_price(frm), __("Shop"));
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
		d.fields_dict.normal.$wrapper.html(`<div class="text-muted small dk-tenant-note">
			${__("Normal price on this plan: first year {0} (setup {1} + 12 × {2}), each later year {3}.", [rs(p.first), rs(p.setup), rs(p.price), rs(p.later)])}</div>`);
		const f = flt(d.get_value("first_year")), l = flt(d.get_value("later_year"));
		const line = (label, final, normal) => {
			if (!final) return "";
			const off = pct(normal, final);
			const words = off >= 0 ? __("{0}% off", [off]) : __("{0}% above the normal price", [-off]);
			return `<div><b>${label}: ${rs(final)}</b> ${__("instead of")} ${rs(normal)} → <b>${words}</b> · ${__("about {0} a month", [rs(final / 12)])}</div>`;
		};
		d.fields_dict.result.$wrapper.html(f || l ? `<div class="dk-tenant-note">${line(__("First year"), f, p.first)}${line(__("Each later year"), l, p.later)}</div>` : "");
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

// 2026-12-23 (owner: modern look): a summary strip between the banner and the tabs, so the address,
// plan, dates, staff and last backup stay in view on every tab; the address opens the shop and has Copy.
// The Health tab starts with the same numbers as cards. Read-only: it only shows saved fields.
const BACKUP_OLD_HOURS = 48;
function draw_summary(frm) {
	frm.layout.wrapper.find(".dk-tenant-summary-wrap").remove();
	frm.fields_dict.sec_health && $(frm.fields_dict.sec_health.wrapper).find(".dk-tenant-stats").remove();
	const doc = frm.doc;
	// The strip shows the address (with Copy), so the Overview tab does not say it again.
	frm.toggle_display("site_name", frm.is_new() || !doc.site_name);
	frm.toggle_display("product", frm.is_new() || !doc.site_name); // shown in the strip next to the plan
	if (frm.is_new() || !doc.site_name) return;
	const esc = frappe.utils.escape_html;
	const day = (v) => (v ? frappe.datetime.str_to_user(v).split(" ")[0] : "");
	const ago = (v) => (v ? frappe.datetime.prettyDate(v) : __("never"));
	const old_backup = doc.provisioned && (!doc.last_backup
		|| moment().diff(moment(doc.last_backup), "hours") > BACKUP_OLD_HOURS);
	const items = [];
	const add = (label, value, tone) => value !== "" && value != null && items.push(
		`<div class="dk-sum-item"><div class="dk-sum-label">${esc(label)}</div><div class="dk-sum-value${tone ? " dk-sum-value--" + tone : ""}">${value}</div></div>`);
	const address = doc.provisioned
		? `<a href="${esc(shop_url(doc))}" target="_blank" rel="noopener">${esc(doc.site_name)}</a>
			<button type="button" class="btn btn-default btn-xs icon-btn dk-sum-copy" title="${esc(__("Copy address"))}" aria-label="${esc(__("Copy address"))}">${frappe.utils.icon("copy", "sm")}</button>`
		: `${esc(doc.site_name)} <span class="text-muted">· ${esc(__("not created yet"))}</span>`;
	add(__("Shop address"), address);
	add(__("Plan"), esc([doc.plan, doc.product].filter(Boolean).join(" · ")));
	if (doc.status === "trial" && doc.trial_ends) add(__("Free trial ends"), esc(day(doc.trial_ends)));
	else if (doc.paid_until) add(__("Paid until"), esc(day(doc.paid_until)), doc.status === "grace" ? "warn" : "");
	if (doc.provisioned) {
		add(__("Staff users"), esc(String(doc.users_count || 0)));
		add(__("Last backup"), esc(ago(doc.last_backup)), old_backup ? "warn" : "");
	}
	// Inside Frappe's own section / column boxes, so its edges line up with the fields below at any width.
	const $strip = $(`<div class="form-section dk-tenant-summary-wrap"><div class="section-body"><div class="form-column col-sm-12">
		<div class="dk-tenant-summary">${items.join("")}</div></div></div></div>`);
	$strip.on("click", ".dk-sum-copy", (e) => {
		frappe.utils.copy_to_clipboard(shop_url(doc)); // Frappe also says "Copied to clipboard"
		const $b = $(e.currentTarget).html(frappe.utils.icon("check", "sm")).attr("title", __("Copied"));
		setTimeout(() => $b.html(frappe.utils.icon("copy", "sm")).attr("title", __("Copy address")), 2000);
	});
	frm.layout.page.before($strip);

	// The cards replace the Health boxes (they said the same things again just below, in two uneven columns).
	// A class, not toggle_display: with every field hidden Frappe would hide the whole section, cards too.
	for (const f of ["provisioned", "users_count", "bills_this_month", "db_size_mb", "last_sign_in", "last_backup", "health_checked", "last_error"]) {
		frm.fields_dict[f] && $(frm.fields_dict[f].wrapper).toggleClass("dk-replaced", !!doc.provisioned);
	}
	if (!doc.provisioned || !frm.fields_dict.sec_health) return;
	const stat = (label, value, tone) => `<div class="dk-stat${tone ? " dk-stat--" + tone : ""}"><div class="dk-stat-label">${esc(label)}</div><div class="dk-stat-value">${esc(value)}</div></div>`;
	const mb = doc.db_size_mb ? `${format_number(doc.db_size_mb, null, 1)} MB` : "—";
	$(`<div class="dk-tenant-stats">
		${stat(__("Staff users"), String(doc.users_count || 0))}
		${stat(__("Bills this month"), String(doc.bills_this_month || 0))}
		${stat(__("Database size"), mb)}
		${stat(__("Last backup"), ago(doc.last_backup), old_backup ? "warn" : "")}
		${stat(__("Last staff sign-in"), ago(doc.last_sign_in))}
		${stat(__("Health checked"), ago(doc.health_checked))}
	</div>${doc.last_error ? `<div class="dk-tenant-error"><b>${esc(__("Last problem"))}:</b> ${esc(doc.last_error)}</div>` : ""}`)
		.insertBefore($(frm.fields_dict.sec_health.wrapper).children(".section-body").first()); // the body is a flex row of columns
}

// 2026-12-23: the Address name hint shows this server's real address ("stg-…" on staging; it said
// .deskanion.com everywhere) and, while typing a new client, the address it will get.
function address_hint(frm) {
	const pattern = frappe.boot.erp_panel_site_pattern;
	if (!pattern) return;
	// Same cleaning as the server (rules.normalise_slug) and the /start page.
	const typed = (frm.doc.slug || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "")
		.replace(/-{2,}/g, "-").slice(0, 40).replace(/-+$/, "");
	const text = !frm.is_new() && frm.doc.site_name ? __("Shop opens at {0}. Cannot be changed.", [frm.doc.site_name])
		: __("Shop opens at {0}. Cannot be changed later.", [typed ? pattern.replace("NAME", typed) : pattern]);
	frm.set_df_property("slug", "description", frappe.utils.escape_html(text));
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
	if (action === "owner_sign_in" && !(frm.doc.owner_email || "").trim()) {
		frappe.msgprint(__("Type the new Owner email on this page and save first.")); // it asked "change to ?"
		return;
	}
	if (!spec.ask) return go();
	// A function, so a "$" in a shop name is kept as typed ("$&" in a plain replace string is special).
	const fill = { "{0}": action === "create" ? frm.doc.site_name : frm.doc.shop_name, "{1}": frm.doc.owner_email || "" };
	const text = spec.ask.replace(/\{[01]\}/g, (k) => frappe.utils.escape_html(fill[k] || ""));
	if (spec.warn) frappe.warn(spec.label + "?", text, go, spec.label, false);
	else frappe.confirm(text, go);
}

// Every sign-in box: Copy says "Copied" for a moment (2026-12-23; only the Owner password box did).
function copy_secret(d, text) {
	frappe.utils.copy_to_clipboard(text);
	const $b = d.get_primary_btn().text(__("Copied"));
	setTimeout(() => $b.text(__("Copy")), 2000);
}

function show_logins(frm) {
	frappe.call({ method: "erp_control.ops.show_logins", type: "POST", args: { tenant: frm.doc.name } }).then((r) => {
		const text = (r.message || []).join("\n");
		const d = new frappe.ui.Dialog({
			title: __("First sign-in details"),
			fields: [
				{ fieldtype: "HTML", options: `<p class="text-muted">${__("Give these to the shop owner in person or on a call. Each person changes the password at first sign-in. This viewing is logged.")}</p><pre class="dk-tenant-secret">${frappe.utils.escape_html(text)}</pre>` },
			],
			primary_action_label: __("Copy"),
			primary_action: () => copy_secret(d, text),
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
				{ fieldtype: "HTML", options: `<p class="text-muted">${__("For your own support work only. Never give it to the shop: the owner uses the Owner sign-in. This viewing is logged.")}</p><p>${__("User")}: <b>Administrator</b></p><pre class="dk-tenant-secret">${frappe.utils.escape_html(text)}</pre>` },
			],
			primary_action_label: __("Copy"),
			primary_action: () => copy_secret(d, text),
		});
		d.show();
	});
}

function show_owner_password(frm) {
	frappe.call({ method: "erp_control.ops.show_owner_password", type: "POST", args: { tenant: frm.doc.name } }).then((r) => {
		const text = (r.message && r.message.password) || "";
		const owner = (r.message && r.message.owner) || "";
		const page_email = (frm.doc.owner_email || "").trim().toLowerCase();
		// The sign-in the shop actually set the password on, not just the email on this page.
		const differs = owner && page_email && owner.toLowerCase() !== page_email;
		const warn = differs ? `<p class="text-danger">${__("This is NOT the Owner email on this page ({0}). Sign in with the address above.", [frappe.utils.escape_html(frm.doc.owner_email)])}</p>` : "";
		// 2026-12-23: shown once and removed from the panel when it opens, so Esc or a click beside the
		// box no longer closes it; only the × does. Copy says "Copied" for a moment.
		const d = new frappe.ui.Dialog({
			title: __("New Owner password"),
			static: true,
			fields: [
				{ fieldtype: "HTML", options: `<p class="text-muted">${__("Shown only this once: it is now removed from the panel. Read it to the owner on a call (never by email or WhatsApp) and ask them to change it after signing in. This viewing is logged.")}</p><p>${__("Sign-in")}: <b>${frappe.utils.escape_html(owner || frm.doc.owner_email || "")}</b></p>${warn}<pre class="dk-tenant-secret">${frappe.utils.escape_html(text)}</pre>` },
			],
			primary_action_label: __("Copy"),
			primary_action: () => copy_secret(d, text),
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
