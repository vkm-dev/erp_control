<!-- changed: 2027-01-02 · part: Running the servers -->
# Open decisions and troubleshooting (deployment)

## Open decisions and planned changes (deployment)

| # | Topic | State | Notes |
|---|---|---|---|
| 1 | **Owner-only shop creation + welcome email + Staff screen (T-073)** | built 2026-11-29 (dev, ADR-057); goes live with the next release (part J) | Create shop makes only the Owner and emails him the shop link, his login and a set-your-password link (no password in the mail). The Owner adds staff in his shop with a predefined role; staff without an email get `ROLE.SHOP@deskanion.com` (e.g. `cashier.demo@deskanion.com`). If the mail does not arrive: panel buttons **Send set-password link again** and **Make new Owner password** (shown once, logged). Needs Cloudflare Email Routing **catch-all = Drop, enabled** (no bounces). Shops made before keep their 5 users. DEPLOYMENT-LOG D-23, Q-14 |
| 1b | **Repeatable shop-creation test on staging (T-074)** | decided 2026-11-29, planned after the first deployment | (1) `erp.sh smoke-create` (staging only): makes a throwaway shop through the panel's own code, checks it (site answers, company, items, Owner login, saved passwords readable) and deletes it again; PASS or the failing step; a fixed step of every release (part J). (2) Optional: the staging panel adds/removes the `stg-NAME` Cloudflare record itself through the Cloudflare API (token limited to DNS edit of deskanion.com). (3) A safe "delete test shop" that refuses to run on production. Until then: creation is proven without DNS by Create shop → Action log done → `erp.sh check` lists `OK https://stg-NAME…` (the check talks to the shop on the server, not through Cloudflare); a DNS record is only needed to open it in a browser. DEPLOYMENT-LOG Q-15 |
| 2 | Cloudflare catch-all Drop | to do (2 minutes), before the release with T-073 | Email Routing → Routing rules → Catch-all → Action **Drop** → **Enabled** |
| 3 | **erp_control v0.1.2** (encryption key at shop creation) | done 2026-11-29: release 2026.11.29-2 on staging and production | — |
| 4 | Backups more often than nightly (or MariaDB binary logs) | twice a day built 2026-12-03 (14:00 added); binary logs not planned | after the release: run `install-cron` again and add the `midday` delete rule (part F3) |
| 5 | Passkeys (MFA) on the panel's Cloudflare Access | optional | part P3 step 7 |
| 6 | `erp.sh init` checks the certificate files itself | suggested, not built | would stop quote marks / cut-off keys before Caddy fails (part G4) |
| 7 | Privacy notice (DPDP Act) | built 2026-11-30 (T-079) at `admin.deskanion.com/privacy` | add the `privacy` Bypass path (P3); optional Cloudflare redirect from `deskanion.com/privacy`; a lawyer reads it once before paid customers |
| 8 | Pricing and plan names | suggestion only (Q-19) | Trial / Basic / Business / Pro; special price = a separate plan for that shop; check with 5–10 traders |
| 9 | Counter: hint when the item search finds no priced item | suggested, not built | D-35 |
| 10 | Keep-safe kit made and stored (part K2) | to do before the first real customer | one command: `bash deploy/make-kit.sh` on the Mac; refresh it after any change to a `secrets/` folder; DEPLOYMENT-LOG Q-23 |

## Troubleshooting

| Problem | Likely cause / fix |
|---|---|
| Oracle: VCN or bucket list is empty | Compartment filter on the left is not **deskanion (root)** |
| Oracle: yellow "Free Tier account… Free Trial" banner | Pay As You Go upgrade not active yet (part B2) |
| Oracle: cannot find Boot volumes under Storage | New console: Compute → Instances → the instance → **Storage** tab (part D4) |
| Oracle: no "Lifecycle policy rules" under the bucket's Management tab | They are under the bucket's **Policies** tab (part F3) |
| "Out of capacity" creating the VM | Part D1: retry later or in another fault domain; Pay As You Go helps |
| `ssh`: Permission denied (publickey) | The pasted public key was wrong or incomplete; or you used the old IP after reserving one (D3) |
| git clone: "Invalid username or token. Password authentication is not supported" | You typed your GitHub password. Paste the **deskanion-erp-read** token instead (G1) |
| git clone: "destination path already exists" | `rm -rf /opt/deskanion-erp/erp-platform`, then clone again |
| server-setup: "Could not get lock /var/lib/dpkg/lock-frontend … unattended-upgr" | Ubuntu is installing its own updates. Wait for READY (G2), run the setup again |
| `docker: permission denied` after server-setup | Log out and in again (`exit`, `ssh …`) |
| Browser: Cloudflare "Host Error" page (521/522) | Cloudflare cannot reach the server: run the 4 checks in part H ("Site does not open"): wrong IP in the record, Caddy restarting, firewall, security list |
| `erp.sh status`: caddy **Restarting**; logs say "failed to find any PEM data" | `origin.pem`/`origin.key` have quote marks or are cut off: part G4 check and fix, then `erp.sh up` |
| Cloudflare error 526 | SSL mode is not Full (strict), or `origin.pem`/`origin.key` are wrong or swapped |
| "Forbidden" page | Request did not come through Cloudflare (record not Proxied, or you used the raw IP) |
| 404 "site does not exist" | No shop with that name on this server (`erp.sh check` lists them); staging names start with `stg-` |
| Test mail fails: "502 5.7.0 Please authenticate first" | `bash deploy/server/erp.sh mail` (sets `smtp_no_ehlo_after_auth`, part E2 c); other errors: table in E2 d |
| Mails land in spam, or arrive from "Frappe" | Brevo domain not Authenticated, two SPF records, no DMARC (E2 b), or `erp.sh mail` not run after editing `SMTP_*` |
| "Two-step sign-in NOT switched on: …" | The shop has no real owner email, or the server cannot send email yet (E2 c), then **Send changes** |
| `deploy` stopped at "failed to upgrade" | Read the error above it. Shops are in maintenance mode, safe. If the cause was outside the code (disk full, database restarted), fix it and run the same `deploy TAG` again: it finishes the upgrade of every shop and takes them out of maintenance (2027-01-02). If the code is wrong, `deploy` a new build, or `erp.sh rollback --restore-data` |
| Build killed / out of memory | Swap missing: re-run `server-setup.sh` (it adds 4 GB swap); `free -h` should show it. Or `erp.sh down`, build, `erp.sh up` |
| Panel popup "Failed to decrypt key Tenant.SLUG.initial_logins / shop_admin_password … Encryption key is invalid" | The panel saved a password with a key that was later replaced (before 2026-11-29 Frappe made the key only on first use, and the web process and a worker each made their own; fixed: every site now gets its key at creation, `erp.sh deploy`/`admin-site` add a missing one and never replace one). The shop itself is fine. Recover: remove the unreadable items and make new staff passwords (no password is shown): `docker exec -i deskanion-erp-backend-1 bash -c 'cd /home/frappe/frappe-bench && bench --site stg-admin.deskanion.com console 2>&1' <<'PY' \| grep RESULT` then the line `exec("import json\nfrom frappe.utils.password import remove_encrypted_password, set_encrypted_password\nfrom erp_control import ops\nfor f in ('initial_logins', 'shop_admin_password'):\n    remove_encrypted_password('Tenant', 'SLUG', f)\nfrappe.db.commit()\nlines = ops.shop('stg-SLUG.deskanion.com', 'passwords')['lines']\nset_encrypted_password('Tenant', 'SLUG', json.dumps(lines), 'initial_logins')\nfrappe.db.commit()\nprint('RESULT OK', len(lines))", {"frappe": frappe})` and `PY`; then in the panel **Make new Administrator password**. After a restart (`erp.sh stop && erp.sh up`) check first: if the popup is gone, nothing else is needed |
| Panel: "This server cannot create shops yet" | The `queue-long` worker has no database root password: the server's scripts are older than the release. `git pull --ff-only`, then `erp.sh stop && erp.sh up` |
| Panel action stays "waiting" | Workers are not running or started before `erp_control` existed: `erp.sh status`, then `erp.sh stop && erp.sh up`. A lost waiting action expires by itself |
| Panel: "…already exists on this server and was not made by this panel" | A shop made by `erp.sh new-shop` or by hand has that address. Pick another address name |
| `/start` asks for a Cloudflare login | The Bypass app in part P3 is missing a path |
