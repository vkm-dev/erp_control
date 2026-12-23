// Tabs above a panel list (2026-12-23): Clients, Payments, Action log. One row of underline tabs (look:
// panel.css .dk-list-tabs); a tab is a set of filters; the tab whose filters match the list's filters now is
// the selected one, also after the filter boxes were used directly ("All" = no filter).
// Use: in listview_settings, onload(lv) { dk_list_tabs.add(lv, TABS, label) } and refresh(lv) { dk_list_tabs.refresh(lv, TABS) }.
// TABS: [[key, label, filters or null], ...].
window.dk_list_tabs = (() => {
	const key = (f) => `${f[1]}|${f[2]}|${String(Array.isArray(f[3]) ? f[3].join(",") : f[3])}`;
	const same = (a, b) => a.length === b.length && a.map(key).sort().join("&") === b.map(key).sort().join("&");

	function current(listview, tabs) {
		const now = listview.filter_area ? listview.filter_area.get() : [];
		const hit = tabs.find(([, , filters]) => same(filters || [], now));
		return hit ? hit[0] : "";
	}

	function add(listview, tabs, label) {
		if (listview.$dk_tabs) return;
		const esc = frappe.utils.escape_html;
		listview.$dk_tabs = $(`<div class="dk-list-tabs" role="tablist" aria-label="${esc(label)}">
			${tabs.map(([k, words]) => `<button type="button" role="tab" class="dk-list-tab" data-tab="${esc(k)}">${esc(words)}</button>`).join("")}
		</div>`).prependTo(listview.$frappe_list);
		listview.$dk_tabs.on("click", ".dk-list-tab", async (e) => {
			const tab = tabs.find((t) => t[0] === e.currentTarget.dataset.tab);
			await listview.filter_area.clear(false);
			if (tab[2]) await listview.filter_area.add(tab[2]);
			else listview.refresh();
		});
	}

	function refresh(listview, tabs) {
		if (!listview.$dk_tabs) return;
		const on = current(listview, tabs);
		listview.$dk_tabs.find(".dk-list-tab").each((_, b) => {
			const active = b.dataset.tab === on;
			$(b).toggleClass("active", active).attr("aria-selected", active ? "true" : "false");
		});
	}

	return { add, refresh, current };
})();
