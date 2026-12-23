// Plain words for the panel's stored values (2026-12-23, Gemini panel review C6): one list for lists,
// filters and record pages, so "owner_password" or "unpaid" never shows on a screen. Feature names come
// from the server (erp_control.rules.FEATURES, sent at sign-in by erp_control.boot).
(function () {
	const w = (window.erp_panel = window.erp_panel || {});
	w.ACTION = {
		create: __("Create shop"), apply: __("Send changes"), pause: __("Pause"), resume: __("Resume"),
		close: __("Close"), health: __("Health check"), backup: __("Backup"), payment: __("Payment"),
		signup: __("Sign-up"), logins: __("Sign-in details"), reminder: __("Reminder"), billing: __("Billing"),
		admin_password: __("New Administrator password"), owner_link: __("Set-password link"),
		owner_password: __("New Owner password"), owner_sign_in: __("Change Owner sign-in email"),
	};
	w.RESULT = { queued: __("Waiting"), running: __("Running"), done: __("Done"), failed: __("Failed") };
	w.NUMBER_STYLE = { slash: __("Slash, e.g. DM/26-27/00010"), dash: __("Dash, e.g. DM-2627-00010") };
	w.PAUSED_REASON = { manual: __("Paused by you"), unpaid: __("Not paid") };
	w.features = () => {
		const f = (frappe.boot && frappe.boot.erp_panel_features) || {};
		return Object.fromEntries(Object.entries(f).map(([k, v]) => [k, __(v)]));
	};
	// [{value, label}] for a Select (Frappe shows the label, stores the value); blank adds an empty choice.
	w.options = (words, blank) => (blank ? [{ value: "", label: "" }] : []).concat(
		Object.entries(words).map(([value, label]) => ({ value, label })));
	w.word = (words, value) => (value && words[value]) || value || "";
})();
