<!-- changed: 2026-12-15 · part: Laptop and demos -->
# Laptop: daily commands, shops and seeing a change

Your Mac runs the whole system in Docker (the "dev" setup), with the same apps as the servers. Everything here is typed in **Terminal**, in `~/Documents/Projects/erp/erp-platform`. Shortcut, once: `echo "alias dev='bash ~/Documents/Projects/erp/erp-platform/deploy/dev.sh'" >> ~/.zshrc && source ~/.zshrc`, then `dev up` instead of `bash deploy/dev.sh up`.

## 1. The shops on the laptop

| Address | What | Sign in |
|---|---|---|
| `http://admin.deskanion.localhost:18000` | the admin panel (same as admin.deskanion.com) | `Administrator`, password = `ADMIN_PASSWORD` in `~/Documents/Projects/erp/.private/runtime.env` (open the file; never paste it in chat) |
| `http://demo.deskanion.localhost:18000` | **Demo Mandi**, made by the panel, a few weeks of demo data | Owner and staff in `.private/logins-demo.txt` |
| `http://bigshop.deskanion.localhost:18000` | **Big Load Mandi**: a year of a busy shop (about 50,000 bills), for speed checks only (chapter **Load-test shop**) | Owner `owner.bigshop@example.com`: panel → Clients → bigshop → *Make new Owner password* |

`*.localhost` addresses need no hosts file. A new laptop shop: admin panel → Clients → + Add → **Create shop** (it becomes `NAME.deskanion.localhost`), then `bash deploy/dev.sh hosts` once (PDFs need it).

## 2. Commands

| Command | What it does | When |
|---|---|---|
| `bash deploy/dev.sh up` | starts the containers and the server in the background (data kept) | after the Mac restarts |
| `bash deploy/dev.sh start` | the server in this terminal (Ctrl+C stops it) | to watch its messages |
| `bash deploy/dev.sh status` / `stop` | are the containers running? / stop them (data kept) | |
| `bash deploy/dev.sh refresh demo` | clears one shop's cache (`admin`, or nothing = every shop) | a screen (JS) or print layout changed |
| `bash deploy/dev.sh update` | builds our apps, migrates **every** laptop shop, clears caches | new fields, pages, hooks, patches |
| `bash deploy/dev.sh seed-demo demo.deskanion.localhost veg` | adds today's rates and a few demo bills (safe to repeat) | the morning of a demo |
| `bash deploy/dev.sh test demo.deskanion.localhost erp_mandi` | the shop's automatic checks (add `--module erp_mandi.tests.test_cash_sale` for one file) | after code changes |
| `bash deploy/dev.sh test admin.deskanion.localhost erp_control` | the admin panel's checks | |
| `bash deploy/dev.sh ui-check` | opens the key screens in a browser and checks them; `PASS` or `STOP` | before every deploy |
| `bash deploy/dev.sh speed-check` | times the everyday screens on the big shop (read-only) | after a change to a report or list |
| `bash deploy/dev.sh practice-restore FILE SLUG COPY` | opens a production backup on the Mac (chapter **Check backups**) | restore practice |
| `bash deploy/dev.sh two-step SITE on` / `off` | two-step sign-in for Administrator/Owner (off on the laptop: no email) | |
| `bash deploy/dev.sh shell` | a terminal inside the container (`exit` leaves) | advanced |
| `bash deploy/dev.sh logs` | the server's messages | something fails |

## 3. I changed something: how do I see it?

| What changed | Do |
|---|---|
| Python (`.py`) | nothing: the server reloads itself in about 2 seconds |
| A screen's JS, a print layout | `bash deploy/dev.sh refresh demo`, then a normal reload in the browser |
| New field, page, permission, `hooks.py`, fixtures, patches | `bash deploy/dev.sh update`, restart the server (`stop`, `up`), then **Cmd+Shift+R** |
| Still old | Cmd+Shift+R; still old: `bash deploy/dev.sh stop` then `up` |

**Checking a task in the browser (5 minutes):** sign in as the Owner, click through what the task changed (Claude's report names it); in a private window sign in as a Cashier or Stock keeper and check they see only their own buttons; do one real action end to end (one bill, one payment) and check Shop menu changes.

## 4. Problems and fixes

| You see | Why | Fix |
|---|---|---|
| Page does not load | server not running | `bash deploy/dev.sh up` |
| `Cannot connect to the Docker daemon` | Docker Desktop is closed | open it, wait, `bash deploy/dev.sh up` |
| "Please setup default outgoing Email Account" at sign-in | two-step sign-in is on, the laptop sends no email | `bash deploy/dev.sh two-step demo.deskanion.localhost off` |
| PDF fails with `HostNotFoundError` | a new shop's name is not known inside the container | `bash deploy/dev.sh hosts` |
| Counter: rate missing / not enough stock | no rate set today / sold out | Today's rates screen, or `seed-demo` |
| Screen says "Something went wrong … code: ABC123" | nothing was saved | try once more; else Desk → Error Log, search the code, give it to Claude |
| `Private runtime env must exist with mode 0600` | file permission | `chmod 600 ~/Documents/Projects/erp/.private/runtime.env` |
| Anything else | | the end of `~/Documents/Projects/erp/frappe-bench/logs/frappe.log` |

## 5. Safety rules

1. **Never** run `docker compose down -v` or delete Docker volumes: that deletes every laptop database.
2. Passwords and keys stay in `~/Documents/Projects/erp/.private/`; never in Git, docs or chat.
3. Real customer data on the Mac only as a practice copy, deleted after (`drop-practice`).
4. Shop users get `Mandi …` roles only, never System Manager.
5. A wrong bill is cancelled or returned, never deleted.

## 6. Where things are

| Folder in `~/Documents/Projects/erp/` | What |
|---|---|
| `erp-platform/` | deploy scripts (`deploy/dev.sh`, `deploy/server/erp.sh`), the project's docs and roadmap |
| `frappe-bench/apps/erp_core`, `erp_mandi`, `erp_control` | our code (each its own Git repo); `frappe`, `erpnext` are never edited |
| `frappe-bench/apps/erp_control/erp_control/developer_guide/` | **this guide** (one Markdown file per chapter) |
| `frappe-bench/apps/erp_mandi/erp_mandi/user_guide/` | the shops' Help |
| `frappe-bench/sites/` | one folder per laptop shop |
| `.private/` | passwords, logins, the backup key: never share |

A brand-new Mac: `docs/DOCKER_SETUP.md` §10 (init, validate, up, bootstrap), then make the shops in the panel.
