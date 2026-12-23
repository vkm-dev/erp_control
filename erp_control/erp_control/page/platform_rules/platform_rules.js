// Rules (user request 2026-11-30): every agreed platform rule with why, example and where it is written.
// Data: erp_control/platform_rules.py. Fields and buttons: the shared kit (erp_core deskanion.css).
frappe.pages["platform-rules"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Rules"), single_column: true });
	const esc = (v) => frappe.utils.escape_html(v == null ? "" : String(v));
	// Look: erp_control/public/css/panel.css (.platform-rules); two columns on wide screens, one on phones.
	// Kit page (2026-12-20): .dk-page gives the shared focus ring, field labels and button heights.
	const $body = $(`<div class="platform-rules dk-page"></div>`).appendTo(page.main);
	if (page.page_form) page.page_form.addClass("dk-page");  // the "Find a rule" box above the list
	const search = page.add_field({ fieldname: "q", fieldtype: "Data", label: __("Find a rule"), placeholder: __("e.g. password, delete, price"),
		change: () => draw() });
	let data = [];
	const draw = () => {
		const q = (search.get_value() || "").toLowerCase().trim();
		let count = 0;
		const html = data.map((s) => {
			const rows = s.rules.filter((r) => !q || [s.area, r.rule, r.why, r.example, r.source].join(" ").toLowerCase().includes(q));
			if (!rows.length) return "";
			count += rows.length;
			return `<h2 class="pr-area">${esc(s.area)}</h2><div class="pr-grid">` + rows.map((r) => `
				<div class="pr-card">
					<div class="pr-rule">${esc(r.rule)}</div>
					<div class="pr-why">${__("Why")}: ${esc(r.why)}</div>
					<div class="pr-why">${__("Example")}: ${esc(r.example)}</div>
					<div class="pr-src">${__("Written in")}: ${esc(r.source)}</div>
				</div>`).join("") + "</div>";
		}).join("");
		const summary = `<p class="pr-count">${esc(count === 1 ? __("1 rule") : __("{0} rules", [count]))}</p>`;
		$body.html(html ? summary + html : `<p class="text-muted">${esc(__("No rule matches."))}</p>`);
	};
	$(search.$input).on("input", frappe.utils.debounce(draw, 200));
	$body.html(window.dk_loader ? dk_loader.html(__("Loading...")) : "");
	frappe.call({
		method: "erp_control.platform_rules.get_rules",
		callback: ({ message }) => { data = message || []; draw(); },
		error: () => { $body.html(`<p class="text-muted">${esc(__("Could not load the rules. Reload the page."))}</p>`); },
	});
};
