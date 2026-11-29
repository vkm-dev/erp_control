# erp_control

Control plane for Deskanion ERP (ADR-053, roadmap T-070). Installed **only** on the admin site
(`admin.deskanion.com`; `admin.localhost` on the laptop). Shop sites never install it.

It keeps tenant records only — slug, plan, status, dates, limits, contact, payments and an action
log — never shop data. Operations on shops (create, apply plan, pause, health) come in T-070 step 3.
