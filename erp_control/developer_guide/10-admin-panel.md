<!-- changed: 2026-12-23 · part: Running the servers -->
# P. The admin panel (admin.deskanion.com)

## P. The admin panel (admin.deskanion.com)

The panel is its own site with only the `erp_control` app (ADR-053). It holds client records, plans, payments and each shop's kept passwords, **never shop data**. From it you make every shop, record payments, pause/resume, switch two-step per shop, check health and back up. One per server: `admin.deskanion.com` on production, `stg-admin.deskanion.com` on staging (a test panel that makes `stg-` shops).

**1. Make it** (once per server, after the first `deploy`):
```bash
bash deploy/server/erp.sh admin-site     # safe to run again; ends with "OK https://…admin.deskanion.com"
```
Production: the `*` record already covers `admin`. Staging: the `stg-admin` record (part E2). Sign in as **Administrator** with `ADMIN_PASSWORD` from `/opt/deskanion-erp/secrets/server.env`. Open **Apps → Shops**. Self sign-up is **off** until you switch it on (step 4).

**2. Outgoing email, once for the whole server** (sign-up codes, payment reminders, two-step codes and password resets, for the panel AND every shop; no Email Account per shop): set up in **part E2**, applied by `erp.sh mail`.

**Every morning: Shops → Home.** The four cards count open, free-trial, payment-due and paused shops (click one for the list). Under **Needs attention**, each link shows how many shops are in it; open the ones above 0:
- **Problem**: an action failed (red banner on the shop's page). Fix the cause, run the action again.
- **Not sent to shop**: saved here, not sent yet. Shop → **Send changes to shop**, or it goes tonight.
- **Running now**: actions still working (Action log).
- **Trial ends in 7 days**: call them before the trial ends.
- **Trials not paid** and **New sign-ups**: shops to call.

**Clients** list: tabs at the top (All, Free trial, Paid, Payment due, Paused, Problem). In Status, a red **Problem** flag means the last action failed (point at it to read why), an orange **Not sent** flag means changes wait for Send changes, and a paused shop says *Paused by you* or *Not paid*.

**Payments**: **Record payment** (or a client's page → Record payment). Pick the shop and months; the line at the top says what is due (e.g. ₹2,500 setup + 1 × ₹299 = ₹2,799). Type what was really received; the line then says how much more or less it is. Submit to keep it.

**Action log** (Shops → Action log): one row per action with the shop, the action, what happened and when it started; the coloured pill says Waiting, Running, Done or Failed. Filter by shop, action or result at the top.

A client's page has tabs: **Overview** (status, plan, dates, special price, notes), **Owner**, **Shop setup**, **Features** and **Health** (staff users, bills this month, last backup, last problem).

**Plans.** The panel starts with one plan, **Free trial** (every feature on, no limits, price 0), also used for self sign-up. Edit it or add paid plans under **Shops → Plans** before the first real client; a shop needs a plan.

**3. Lock the panel with Cloudflare Access** (free up to 50 people). **Why:** the panel can create, pause and read every shop's passwords. Access is a guard at the gate: before anyone even sees the ERP login page, Cloudflare checks they are on your list (an email code). Two doors, two logins: **door 1** Cloudflare (your Gmail + a code), **door 2** the ERP (Administrator + password).

Screens as of 2026-11-29 (dashboard → **Zero Trust**; first time: pick a team name and the Free plan; ours is `royal-feather-a9d9.cloudflareaccess.com`):

1. **Add the email-code login once:** **Integrations → Identity providers → + Add an identity provider → One-time PIN → Save**. **Why:** at first only "Cloudflare" (sign in with a Cloudflare account) is listed, which works only for emails that have a Cloudflare account. The list must show **Cloudflare** and **One-time PIN**.
2. **Access controls → Applications → Add an application → Self-hosted** ("Create new self-hosted application"):
   - *Destinations → Public hostnames:* Subdomain `stg-admin` (production: `admin`), Domain `deskanion.com`, Path **empty** (= the whole panel). Do not add private hostnames, private IPs or Workers. Leave "browser-based RDP, SSH, VNC" **Off**.
   - *Access policies:* **Create new policy**: name `Only me`, Action **Allow**, Include → **Emails** → your Gmail(s). Every email on this list can reach the panel's login page, so only addresses you control.
   - *Login methods* (under Additional settings / Authentication; if not shown, all providers are allowed): **One-time PIN** (and Cloudflare if you like).
   - Name `Deskanion ERP admin (staging)` (production: `Deskanion ERP admin`), session 24 hours → **Create / Save** (click through to the very end, or nothing is saved).
3. **Do not change** on **Access controls → Access settings**: the MFA methods (leave Off unless you set up passkeys, below), and **never** switch on *"Block traffic to all domains in this account"*: it would block every shop on deskanion.com.
4. **Test** in a fresh private window: `https://stg-admin.deskanion.com` → *Log in to stg-admin* with **Cloudflare** or **Email → Send login code** → code from Gmail → the **ERP login page** → Administrator. An email **not** on the list gets no code (correct). From the Mac, `curl -sI https://stg-admin.deskanion.com/ | head -3` must show a redirect to `…cloudflareaccess.com`, not `HTTP/2 200`.
   - *Landed straight in the ERP without the Administrator login?* An earlier ERP login is still remembered: all incognito windows share one memory until **every** incognito window is closed. Close them all and test again; log out of the ERP when done.
   - *ERP login page with no Cloudflare page at all?* The application was not saved or its hostname is wrong (step 2).
5. **Second app, only if self sign-up is on later:** "Deskanion ERP sign-up (public)", same domain, policy action **Bypass**, include **Everyone**, these paths one per line (a more exact path wins over the whole site): `privacy` (the privacy notice, T-079: public even when sign-up is off) · `start` · `api/method/erp_control.signup.request_code` · `api/method/erp_control.signup.confirm` · `assets` · `website_script.js`.
6. Same for production with `admin.deskanion.com` (step 16).
7. **Passkeys (optional, extra):** passkeys are a *second* check after the email code, not a login method. **Access settings → MFA methods → Biometrics On** (Touch ID / Face ID), register on the App Launcher (`https://royal-feather-a9d9.cloudflareaccess.com` → Account) on **at least 2 devices** (Mac + phone, so losing one does not lock you out), then require MFA on the application. Example: ID card at the gate (email code), then your fingerprint.
8. Two-step login inside the ERP for the panel itself: `bash deploy/server/erp.sh two-step admin on` (needs part E2's email). The next Administrator sign-in sets it up. Separate from shop two-step (ADR-056); stays recommended.

**4. Self sign-up (optional; off by default):**
1. Cloudflare → **Turnstile → Add widget**: name "Deskanion ERP sign-up", hostname `admin.deskanion.com` (and `stg-admin.deskanion.com`), mode Managed. Copy the **site key** and **secret key**. **Why:** stops robots from creating fake trial shops.
2. Panel → **Control Settings**: paste both keys into **Cloudflare Turnstile site key / secret key**, set **Most new trials a day** and **Plan for new trials**, tick **Allow traders to start a free trial themselves**. Without the keys a real domain refuses every sign-up.
3. Try it once from a phone: `https://admin.deskanion.com/start` → code by email → a new client appears under **New sign-ups on trial**. Delete test trials by hand.

**5. Backing up and restoring the panel.** The nightly and `deploy` backups include the admin site like any shop. It holds the only kept copy of each panel-made shop's Administrator password, so its off-server copy matters as much as a shop's.
- Put it back: `bash deploy/server/erp.sh restore admin /opt/deskanion-erp/backups/FOLDER/admin.deskanion.com` (type `admin` to confirm; takes a safety copy first).
- After a restore the panel only knows what was in that backup. Re-check: payments recorded since then (record them again), shops made since then (they exist on the server, but the panel does not know them; check `erp.sh check`), and any pause/resume since then (press **Send changes** on each shop so every shop matches the panel).
- Server lost: restore the admin site first, with `--new` (part K).

**6. Emergency only: `erp.sh new-shop`.** Use it only when the panel itself cannot run (for example the admin site is broken and a trader must start today). It asks you to type the shop name, and warns you. A shop made this way is **not in the panel** (no billing, trial end, pause, limits or health; the panel refuses to adopt it later) and its Administrator password is the shared `ADMIN_PASSWORD`. Its 5 logins go to `/opt/deskanion-erp/secrets/logins-SITE.txt`. Fix the panel, then plan to move that trader to a panel-made shop.

---
