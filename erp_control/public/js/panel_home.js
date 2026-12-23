// Shops home (2026-12-23, owner: "modern look"). Loaded on every admin desk page (hooks app_include_js);
// it only acts on the Shops workspace and its four count cards.
// 1. "Add client" at the top right of Shops home.
// 2. A count card is amber (Payment due) or red (Paused) only while its number is above 0; at 0 it stays calm.
(function () {
	const HOME = "Shops";
	const CARD_TONE = { "Shops Payment Due": "warn", "Shops Paused": "bad" };

	const W = frappe.views && frappe.views.Workspace;
	if (W && !W.prototype.dk_home) {
		const setup = W.prototype.setup_actions;
		W.prototype.setup_actions = function (page) {
			const out = setup.apply(this, arguments);
			// Frappe clears the head buttons on each workspace it opens, so the button shows on Shops only.
			if (this.is_read_only && page && page.name === HOME && frappe.model.can_create("Tenant")) {
				this.page.set_primary_action(__("Add client"), () => frappe.new_doc("Tenant"), "add");
			}
			return out;
		};
		W.prototype.dk_home = true;
	}

	const Card = frappe.widget && frappe.widget.widget_factory && frappe.widget.widget_factory.number_card;
	if (Card && !Card.prototype.dk_tone) {
		const tone = function () {
			const kind = CARD_TONE[this.number_card_name || this.name];
			if (!kind || !this.widget) return;
			const on = Number(this.number) > 0;
			this.widget.toggleClass("dk-count--warn", on && kind === "warn").toggleClass("dk-count--bad", on && kind === "bad");
		};
		for (const name of ["render_number", "draw_number"]) {
			const draw = Card.prototype[name];
			if (!draw) continue;
			Card.prototype[name] = function () {
				const out = draw.apply(this, arguments);
				tone.call(this);
				return out;
			};
		}
		Card.prototype.dk_tone = true;
	}
})();
