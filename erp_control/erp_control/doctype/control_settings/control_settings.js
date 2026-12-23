// Panel settings (2026-12-11, UI review): the page says "Settings", as in the side menu, not the
// table name "Control Settings".
// 2026-12-23 (owner: modern look): two columns; a badge at the top says whether the Start free trial page
// takes sign-ups (Live: switched on and a plan picked, as www/start.py decides) and how many started today;
// "Open sign-up page" opens /start. The sign-up fields show only while sign-up is switched on.
frappe.ui.form.on("Control Settings", {
	refresh(frm) {
		frm.page.set_title(__("Settings"));
		frm.add_custom_button(__("Open sign-up page"), () => window.open("/start", "_blank", "noopener"));
		signup_badge(frm); // the saved state (an unsaved change shows Frappe's "Not saved" instead)
	},
});

async function signup_badge(frm) {
	const doc = frm.doc;
	if (!(doc.allow_self_signup && doc.signup_plan)) {
		frm.page.set_indicator(__("Sign-up: Closed"), "gray");
		return;
	}
	frm.page.set_indicator(__("Sign-up: Live"), "green");
	const today = await frappe.db.count("Tenant", { filters: { source: "Self sign-up", creation: [">=", frappe.datetime.get_today()] } })
		.catch(() => null);
	if (today == null || !(frm.doc.allow_self_signup && frm.doc.signup_plan)) return; // switched off meanwhile
	frm.page.set_indicator(__("Sign-up: Live · {0} of {1} today", [today, doc.daily_signup_cap || 0]),
		today >= (doc.daily_signup_cap || 0) ? "orange" : "green");
}
