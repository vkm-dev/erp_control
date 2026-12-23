// Action log (T-070 step 4). 2026-12-23 (Gemini panel review): each row shows the shop, the action in plain
// words, what happened and when it started (Started); the Result is the coloured pill. Words: public/js/panel_words.js.
const TA_LIST_WORDS = window.erp_panel || { ACTION: {}, RESULT: {}, NUMBER_STYLE: {}, PAUSED_REASON: {}, features: () => ({}),
	options: (w, blank) => (blank ? [{ value: "", label: "" }] : []).concat(Object.entries(w).map(([value, label]) => ({ value, label }))),
	word: (w, v) => (v && w[v]) || v || "" }; // words file missing: stored values show as they are, nothing breaks
// 2026-12-23 (owner: modern look): tabs All · Failed · Running · Waiting · Done (public/js/panel_tabs.js).
const ACTION_TABS = [
	["all", __("All"), null],
	["failed", TA_LIST_WORDS.word(TA_LIST_WORDS.RESULT, "failed") || __("Failed"), [["Tenant Action", "status", "=", "failed"]]],
	["running", TA_LIST_WORDS.word(TA_LIST_WORDS.RESULT, "running") || __("Running"), [["Tenant Action", "status", "=", "running"]]],
	["queued", TA_LIST_WORDS.word(TA_LIST_WORDS.RESULT, "queued") || __("Waiting"), [["Tenant Action", "status", "=", "queued"]]],
	["done", TA_LIST_WORDS.word(TA_LIST_WORDS.RESULT, "done") || __("Done"), [["Tenant Action", "status", "=", "done"]]],
];
frappe.listview_settings["Tenant Action"] = {
	add_fields: ["status"],
	hide_name_column: true, // the TACT-… number; the shop, action and message say what it is
	get_indicator(doc) {
		const colour = { queued: "gray", running: "orange", done: "green", failed: "red" }[doc.status] || "gray";
		return [TA_LIST_WORDS.word(TA_LIST_WORDS.RESULT, doc.status), colour, "status,=," + doc.status];
	},
	formatters: {
		action: (value) => frappe.utils.escape_html(TA_LIST_WORDS.word(TA_LIST_WORDS.ACTION, value)),
	},
	refresh(listview) {
		window.dk_list_tabs && dk_list_tabs.refresh(listview, ACTION_TABS);
	},
	onload(listview) {
		window.dk_list_tabs && dk_list_tabs.add(listview, ACTION_TABS, __("Show actions"));
		// The filter boxes above the list offer the same plain words (they stored raw values before).
		for (const [field, words] of [["action", TA_LIST_WORDS.ACTION], ["status", TA_LIST_WORDS.RESULT]]) {
			const f = listview.page.fields_dict[field];
			if (!f) continue;
			f.df.options = TA_LIST_WORDS.options(words, true);
			f.set_options && f.set_options(f.get_value());
		}
	},
};
