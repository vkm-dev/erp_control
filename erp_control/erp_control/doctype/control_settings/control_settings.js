// Panel settings (2026-12-11, UI review): the page says "Settings", as in the side menu, not the
// table name "Control Settings".
frappe.ui.form.on("Control Settings", {
	refresh(frm) {
		frm.page.set_title(__("Settings"));
	},
});
