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
	// Owner 2026-12-24: the area buttons first (each with its own count); then the first area's heading with the
	// search on the right of the same line (it was alone in a bar above). No total next to the heading: it read
	// as that area's count. The box itself never moves (moving it while typing would drop the cursor): draw()
	// writes the first heading next to it. The page's own form bar is left empty and hidden.
	const $chips = $(`<div class="pr-chips-wrap"></div>`).appendTo($body);
	const $head = $(`<div class="pr-head"><div class="pr-head-title"></div><div class="pr-search"></div></div>`).appendTo($body);
	const $list = $(`<div class="pr-list"></div>`).appendTo($body);
	search.$wrapper.appendTo($head.find(".pr-search"));
	search.$input.attr("aria-label", __("Find a rule")); // its label is hidden: the box says what it is
	if (page.page_form) page.page_form.addClass("pr-form-empty");
	let data = [];
	const draw = () => {
		const q = (search.get_value() || "").toLowerCase().trim();
		const areas = [];
		let first = true;
		const html = data.map((s, i) => {
			const rows = s.rules.filter((r) => !q || [s.area, r.rule, r.why, r.example, r.source].join(" ").toLowerCase().includes(q));
			if (!rows.length) return "";
			areas.push(`<button type="button" class="pr-chip" data-area="${i}">${esc(s.area)} <span class="pr-chip-n">${rows.length}</span></button>`);
			const heading = `<h2 class="pr-area" id="pr-area-${i}">${esc(s.area)}</h2>`;
			if (first) $head.find(".pr-head-title").html(heading); // on the search's line
			const out = (first ? "" : heading) + `<div class="pr-grid">` + rows.map((r) => `
				<div class="pr-card">
					<div class="pr-rule">${esc(r.rule)}</div>
					<div class="pr-why">${__("Why")}: ${esc(r.why)}</div>
					<div class="pr-why">${__("Example")}: ${esc(r.example)}</div>
					<div class="pr-src">${__("Written in")}: ${esc(r.source)}</div>
				</div>`).join("") + "</div>";
			first = false;
			return out;
		}).join("");
		// 2026-12-23 (owner: modern look): one chip per area to jump to it; Clear while a search is typed.
		const clear = q ? ` <button type="button" class="btn btn-default btn-xs pr-clear">${esc(__("Clear"))}</button>` : "";
		if (html) $head.find(".pr-head-title .pr-area").append(clear);
		else $head.find(".pr-head-title").html(`<span class="pr-count">${esc(__("No rule matches."))}</span>${clear}`);
		$chips.html(html && areas.length > 1 ? `<div class="pr-chips">${areas.join("")}</div>` : "");
		$list.html(html);
	};
	$(search.$input).on("input", frappe.utils.debounce(draw, 200));
	// Clear keeps the cursor in the box (mousedown below): leaving the box first made Frappe save the old
	// words back after the clear.
	const clear = async () => { search.$input.val(""); await search.set_value(""); draw(); search.$input.trigger("focus"); };
	$(search.$input).on("keydown", (e) => { if (e.key === "Escape" && search.$input.val()) { e.preventDefault(); clear(); } });
	$body.on("mousedown", ".pr-clear", (e) => e.preventDefault());
	$body.on("click", ".pr-clear", clear);
	$body.on("click", ".pr-chip", (e) => {
		const head = document.getElementById(`pr-area-${e.currentTarget.dataset.area}`);
		head && head.scrollIntoView({ behavior: "smooth", block: "start" });
	});
	$list.html(window.dk_loader ? dk_loader.html(__("Loading...")) : "");
	frappe.call({
		method: "erp_control.platform_rules.get_rules",
		callback: ({ message }) => { data = message || []; draw(); },
		error: () => { $list.html(`<p class="text-muted">${esc(__("Could not load the rules. Reload the page."))}</p>`); },
	});
};
