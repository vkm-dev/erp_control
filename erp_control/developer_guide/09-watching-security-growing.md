<!-- changed: 2026-12-15 · part: Running the servers -->
# L–O. Watching the servers, security, growing, never do this

## L. Watching the servers (free)

- **healthchecks.io** (free): two checks, "deskanion-erp backup" (period 1 day, grace 2 h) and "deskanion-erp check" (period 1 h, grace 30 min). Put their URLs in `server.env` as `HEALTHCHECK_BACKUP_URL` / `HEALTHCHECK_CHECK_URL`. You get an email or phone alert when a backup did not run, or when the hourly `erp.sh check` (containers, disk under 80 %, backup under 15 hours old, every shop answering) fails.
- **UptimeRobot** (free): an HTTPS monitor on one production shop's `/api/method/ping` every 5 minutes.
- **Oracle costs:** Billing → Cost analysis once a month should show ₹0; the ₹500 budget alert (B3) catches surprises.
- Logs: `erp.sh logs backend` (or `frontend`, `db`, `caddy`, `scheduler`). Docker keeps them small. Cron output: `/opt/deskanion-erp/state/cron.log`. Deploy history: `/opt/deskanion-erp/state/deploy.log`.

## M. Security checklist (before the first real shop)

- [ ] SSH keys only (server-setup turns passwords off). Only ports 22 and 443 are open in the security list.
- [ ] Oracle account on Pay As You Go, budget alert on, only ERP resources in this account.
- [ ] `developer_mode` off (production never sets it; `erp.sh bench` refuses it).
- [ ] Server email works (`SMTP_*`, `erp.sh mail`, a test mail arrived in the inbox with SPF/DKIM/DMARC PASS). Each shop made in the panel with the trader's real **owner email**. Shop two-step is optional (ADR-056).
- [ ] Admin site: Cloudflare Access in front of it (only `/start` and the sign-up calls public), panel two-step on (`erp.sh two-step admin on`), Turnstile keys set if self sign-up is on (part P).
- [ ] `/opt/deskanion-erp/secrets` is mode 700 and holds the only copies of passwords on the server. The Mac's `.private/` and your password manager hold the backup private key. Production has **no** `backup-identity.txt`.
- [ ] GitHub tokens: production has only the read-packages token; expiry dates are in your calendar.
- [ ] Cloudflare: Full (strict), Always Use HTTPS. Caddy accepts traffic only from Cloudflare.
- [ ] A backup is copied off-server, and one restore drill has worked (part K).
- [ ] DPDP Act basics: collect only what a shop needs, keep backups encrypted (done), restored copies on staging are deleted after testing (`drop-copy`), and have a written privacy notice and a way for a trader to ask for their data or its deletion.

## N. Growing later (yes, you can)

The servers can grow in place. Each step keeps all data. Take `erp.sh backup` first anyway.

| Need | How | Cost |
|---|---|---|
| More CPU/RAM | Instance → **Stop** → **More actions → Edit → Edit shape** → more OCPU/GB (A1.Flex goes up to 80 OCPU / 512 GB) → **Start**. Then raise `GUNICORN_WORKERS` (2 × OCPU + 1) and `DB_BUFFER_POOL` (about ¼ of RAM) in `server.env` and run `erp.sh up`. About 5 minutes offline. | Above the 2 OCPU / 12 GB free total, Pay As You Go charges about $0.01 per OCPU-hour and $0.0015 per GB-hour (≈ ₹1,200 a month for +1 OCPU / 6 GB; confirm on Oracle's price list) |
| Faster disk | Boot volume → **Edit → VPU** (online, no rebuild) | 20 VPU and up cost money each month |
| More disk | Boot volume → **Edit → size** (no stop needed), then on the server `sudo growpart /dev/sda 1 && sudo resize2fs /dev/sda1` (Oracle shows the exact "rescan" commands after resizing) | Free up to 200 GB in total, then about ₹2–3 per GB a month |
| More email | Brevo paid plan, or ZeptoMail / SES (change `SMTP_*`, run `erp.sh mail`) | per mail |
| Reply as support@ | Zoho Mail Lite; move MX from Cloudflare routing to Zoho; add Zoho's include to the **same** SPF record | about ₹60 a user a month |
| Database on its own server | Later, when one VM is busy: move MariaDB to a separate VM or block volume (`DB_HOST` in server.env), using backup → restore. | One more VM |
| Many shops | ADR-051 "pods": a new production VM is pod 2. New shops go there; an existing shop moves by backup → restore on the new pod → change its Cloudflare record. The address never changes. | per VM |

A rough guide until T-049 measures it: the 1 OCPU / 8 GB production server is fine for about 8–15 small Mandi shops. Grow at about 70 % memory use (shown by `erp.sh check`).

## O. Never do this

| Never | Why | Instead |
|---|---|---|
| `docker volume rm`, `docker system prune --volumes`, `docker volume prune -a` | deletes shops' databases | nothing to clean there; ask first |
| `bench drop-site`, `bench reinstall`, `bench restore` by hand on production | wipes a shop | `erp.sh restore` (takes a safety copy) |
| Terminate the instance with "Permanently delete the attached boot volume" ticked | deletes the whole disk | Stop it instead; for a move, back up first |
| Edit code on the server, or `docker exec` and change files | lost at the next deploy, and untested | change on the Mac → tag → build → deploy |
| Reuse a release tag | you can no longer tell which code a shop runs | next number |
| Copy `server.env`, tokens, `logins-*.txt` or `backup-identity.txt` into Git, chat or email | they open every shop | password manager |
| Type your GitHub password at git's "Password" prompt | GitHub refuses it | paste the read token |
| A second SPF record in Cloudflare | all mail starts failing | edit the one record |
| Put a client's project in the ERP Oracle account | mixes billing, limits and risk | client-testing account / client's own account |
| Deploy to production before staging | untested upgrade on real money data | routine in part J |
| Make shops with `erp.sh new-shop` | the shop is not in the panel (no billing, pause, limits, health) and shares the server-wide Administrator password | panel → Clients → New → Create shop. `new-shop` only when the panel cannot run (part P6) |
| Leave the admin site open to the internet | it can create, pause and read every shop's passwords | Cloudflare Access (part P3) |
