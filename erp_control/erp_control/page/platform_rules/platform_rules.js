// Rules (user request 2026-11-30): every agreed platform rule with why, example and where it is written.
// Data: erp_control/platform_rules.py. Standard Desk screen (the Mandi kit is for shop screens).
frappe.pages["platform-rules"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Rules"), single_column: true });
	const esc = (v) => frappe.utils.escape_html(v == null ? "" : String(v));
	const $body = $(`<div class="platform-rules" style="max-width: 56rem"></div>`).appendTo(page.main);
	const search = page.add_field({ fieldname: "q", fieldtype: "Data", label: __("Find a rule"), placeholder: __("e.g. password, delete, price"),
		change: () => draw() });
	let data = [];
	const draw = () => {
		const q = (search.get_value() || "").toLowerCase().trim();
		const html = data.map((s) => {
			const rows = s.rules.filter((r) => !q || [s.area, r.rule, r.why, r.example, r.source].join(" ").toLowerCase().includes(q));
			if (!rows.length) return "";
			return `<h4 style="margin: 1.5rem 0 .5rem">${esc(s.area)}</h4>` + rows.map((r) => `
				<div class="frappe-card" style="padding: .9rem 1rem; margin-bottom: .6rem">
					<div style="font-weight: 600">${esc(r.rule)}</div>
					<div class="text-muted" style="margin-top: .3rem">${__("Why")}: ${esc(r.why)}</div>
					<div class="text-muted">${__("Example")}: ${esc(r.example)}</div>
					<div class="text-muted small" style="margin-top: .3rem">${__("Written in")}: ${esc(r.source)}</div>
				</div>`).join("");
		}).join("");
		$body.html(html || `<p class="text-muted">${__("No rule matches.")}</p>`);
	};
	$(search.$input).on("input", frappe.utils.debounce(draw, 200));
	frappe.call({ method: "erp_control.platform_rules.get_rules", callback: ({ message }) => { data = message || []; draw(); } });
};
