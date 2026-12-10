// Sign-in page words (2026-12-10). Same file in erp_core (shops) and erp_control (admin panel);
// test_login_page checks they match. The name comes from the server (#erp-login-brand), so the page
// says whose sign-in it is: the shop's name, or Deskanion on the admin panel. Plain words (UI_AND_LANGUAGE.md).
(function () {
	if (document.body.getAttribute("data-path") !== "login") return;
	function run() {
		var tag = document.getElementById("erp-login-brand");
		var brand = {};
		try { brand = JSON.parse((tag && tag.textContent) || "{}"); } catch (e) { brand = {}; }
		var name = brand.name || "";
		function set(selector, text, attr) {
			document.querySelectorAll(selector).forEach(function (el) {
				if (attr) el.setAttribute(attr, text); else el.textContent = text;
			});
		}
		document.querySelectorAll(".page-card-head img.app-logo").forEach(function (img) {
			img.setAttribute("alt", name || "Logo");
		});
		["for-login", "for-email-login"].forEach(function (section) {
			set("section." + section + " .page-card-head h4", name || "Sign in");
			set("section." + section + " .page-card-subtitle", brand.note || "Sign in to continue.");
		});
		set("section.for-forgot .page-card-head h4", "Forgot your password?");
		set("section.for-forgot .page-card-subtitle", "Type your email. We will send you a link to set a new password.");
		set("#login_email, #forgot_email, #login_with_email_link_email", "Your email", "placeholder");
		set("section.for-login .form-login .page-card-actions .es-button[type=submit]", "Sign in");
		set("section.for-login .btn-login-option.btn-login-with-email-link", "Email me a sign-in link instead");
		document.title = name ? "Sign in · " + name : "Sign in";
	}
	if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", run); else run();
})();
