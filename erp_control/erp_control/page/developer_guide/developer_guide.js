// Developer guide (user request 2026-12-15): chapters from erp_control/developer_guide/*.md.
// Builder and look shared with each shop's Help: erp_core/public/js/guide_page.js, deskanion.css.
frappe.pages["developer-guide"].on_page_load = function (wrapper) {
	dk_guide_page(wrapper, { page_name: "developer-guide", title: __("Developer guide"),
		method: "erp_control.developer_guide.get_guide" });
};
