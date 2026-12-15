<!-- changed: 2026-12-15 · part: Servers and releases -->
# G–I. Prepare each server and the first releases

## G. Prepare each server (staging first, about 40 minutes each)

Work in the server Terminal (`ssh ubuntu@STAGING_IP`; production later with PRODUCTION_IP).

### G1. Download the scripts
```bash
sudo mkdir -p /opt/deskanion-erp && sudo chown ubuntu:ubuntu /opt/deskanion-erp
git clone https://vkm-dev@github.com/vkm-dev/erp-platform.git /opt/deskanion-erp/erp-platform
```
**What/why:** line 1 makes the home folder for everything (`/opt/deskanion-erp`) and gives it to the `ubuntu` user; line 2 copies `erp-platform` (the scripts) from GitHub.
At `Password for 'https://vkm-dev@github.com':` **paste the deskanion-erp-read token** (Cmd+V, `github_pat_…`) and press Enter. Do not type your GitHub password. Nothing shows while pasting; that is normal.
**Done when:** `Receiving objects: 100% … done.`
**Failed with "Authentication failed / Invalid username or token"?** The wrong thing was pasted (or typed). Get the token again (or GitHub → the token → **Regenerate token**), then `rm -rf /opt/deskanion-erp/erp-platform` (the empty leftover) and clone again.

### G2. Install what the server needs
```bash
cd /opt/deskanion-erp/erp-platform
bash deploy/server/server-setup.sh
```
**What it does (5–10 min), numbered 1/9 … 9/9:** time zone Asia/Kolkata · system updates and tools (git, age, rclone, jq, fail2ban, automatic security updates) · 4 GB swap (extra memory on disk, so image builds do not run out of memory) · Docker + Compose (with small log files so logs never fill the disk) · opens 443 in the server's own firewall (Oracle's Ubuntu blocks it even when the security list allows it) · SSH keys-only, no root login · folders `secrets` (mode 700), `state`, `backups` · frappe_docker at the pinned version. **Safe to run again:** every step checks what is already done.
**"Could not get lock /var/lib/dpkg/lock-frontend … held by process … (unattended-upgr)":** a new server installs Ubuntu's own security updates in the background for the first minutes, and only one installer can run at a time (like a new phone updating itself). Nothing is broken. Wait, then run the setup again:
```bash
while pgrep -f unattended-upgrade >/dev/null; do echo "Ubuntu is still updating, waiting..."; sleep 20; done; echo "READY"
bash deploy/server/server-setup.sh
```
(The script was changed on 2026-11-29 to wait up to 15 minutes by itself; once that change is committed and pulled, this error does not appear.)
Then log out and back in, so the Docker permission applies:
```bash
exit
ssh ubuntu@SERVER_IP
cd /opt/deskanion-erp/erp-platform
```
**Done when:** step 9/9 finished without an error.

### G3. Settings file
```bash
bash deploy/server/erp.sh init staging          # production server: init production
nano /opt/deskanion-erp/secrets/server.env
```
**What:** `init` copies `server.env.example` to `/opt/deskanion-erp/secrets/server.env` (mode 600) with random `DB_PASSWORD` and `ADMIN_PASSWORD`, and creates the 4 data volumes. It never overwrites an existing file. In nano, check or fill:

| Line | Staging | Production | Why |
|---|---|---|---|
| `ERP_ENV` | `staging` | `production` | set by init; decides shop names (`stg-SLUG` on staging) |
| `ERP_DOMAIN` | `deskanion.com` | same | shop addresses |
| `CUSTOM_IMAGE` | `ghcr.io/vkm-dev/deskanion-erp` | same | where the release image lives |
| `DB_PASSWORD`, `ADMIN_PASSWORD` | leave as made | leave | changing them later breaks the database login |
| `GUNICORN_WORKERS` | `2` | `3` | web workers for 1 OCPU; production has more memory |
| `DB_BUFFER_POOL` | `1G` | `2G` | database memory, about a quarter of RAM |
| `BACKUP_REMOTE` | `oci:deskanion-erp-backups-staging` | `oci:deskanion-erp-backups-production` | where nightly backups go (G7) |
| `PRODUCTION_BACKUP_REMOTE` | `oci:deskanion-erp-backups-production` | empty | staging can rehearse with production copies |
| `SMTP_*` | the 6 lines from E2 c | same | email for every site |
| `HEALTHCHECK_*_URL` | empty for now | from part L | alerts |

Save: **Ctrl+O, Enter, Ctrl+X**.

### G4. Cloudflare certificate (from E4)
```bash
cat > /opt/deskanion-erp/secrets/origin.pem      # paste the "Origin Certificate" block, Enter, then Ctrl+D
cat > /opt/deskanion-erp/secrets/origin.key      # paste the "Private Key" block, Enter, then Ctrl+D
chmod 600 /opt/deskanion-erp/secrets/origin.*
```
**Why:** Caddy (the HTTPS door on the server) shows this certificate to Cloudflare; with Full (strict) Cloudflare accepts only it.

**Paste only the block itself**, from `-----BEGIN …-----` to `-----END …-----`. A password manager often adds **quote marks `"`** around saved text; then Caddy cannot read the file and keeps restarting (happened on 2026-11-29: the site showed Cloudflare's "Host Error" page). Best: copy straight from Cloudflare's **Copy** button into the terminal.

**Check (shows no secret):**
```bash
cd /opt/deskanion-erp/secrets
head -1 origin.pem; tail -1 origin.pem; head -1 origin.key; tail -1 origin.key
sudo openssl x509 -in origin.pem -noout -subject -enddate
sudo openssl pkey -in origin.key -pubout 2>/dev/null | sha256sum | cut -c1-16
sudo openssl x509 -in origin.pem -noout -pubkey | sha256sum | cut -c1-16
cd /opt/deskanion-erp/erp-platform
```
**Done when:** the four lines are exactly `-----BEGIN CERTIFICATE-----`, `-----END CERTIFICATE-----`, `-----BEGIN PRIVATE KEY-----`, `-----END PRIVATE KEY-----` (no `"`), the subject says *CloudFlare Origin Certificate* (ends about 15 years from now), and the last two lines are the **same** 16 characters (= key and certificate belong together). `e3b0c44298fc1c14` means "empty / unreadable".
**Quote marks found?** Remove them, then check again:
```bash
cd /opt/deskanion-erp/secrets && sudo sed -i -e 's/^"//' -e 's/"$//' -e '/^[[:space:]]*$/d' origin.pem origin.key && sudo chmod 600 origin.* && cd -
```
(`sed` removes a `"` at the start or end of a line and the empty line left behind.) If the key has no `-----END PRIVATE KEY-----` line it was cut off: Cloudflare → SSL/TLS → Origin Server → **Revoke** it, **Create Certificate** again, paste again. After fixing on a running server: `bash deploy/server/erp.sh up`.

### G5. Log in to the image registry
```bash
docker login ghcr.io -u vkm-dev       # Password: paste packages-WRITE token on staging, packages-READ token on production
```
**Why:** release images are private on GitHub's registry. Staging uploads the image it builds; production only downloads it. **Done when:** `Login Succeeded`.

### G6. Staging only: the build recipe
```bash
cp deploy/server/apps.json.example /opt/deskanion-erp/secrets/apps.json
chmod 600 /opt/deskanion-erp/secrets/apps.json
nano /opt/deskanion-erp/secrets/apps.json
```
Replace `GITHUB_READ_TOKEN` (3 places) with the **deskanion-erp-read** token, and `ERP_CORE_TAG` / `ERP_MANDI_TAG` / `ERP_CONTROL_TAG` with any version (e.g. `v0.1.0`): `erp.sh build latest` replaces them with the newest versions by itself. **Why:** the build downloads ERPNext and your 3 apps at exactly the versions written here; the token lets it read your private repos.

### G7. Off-server backups (details in part K)
```bash
nano /opt/deskanion-erp/secrets/rclone.conf        # the [oci] block from part K, with your keys and namespace
chmod 600 /opt/deskanion-erp/secrets/rclone.conf
echo 'age1...YOUR_PUBLIC_KEY' > /opt/deskanion-erp/secrets/backup-recipient.txt
```
Staging only, also the private key (needed to open production copies for rehearsals):
```bash
nano /opt/deskanion-erp/secrets/backup-identity.txt     # paste the whole private key file from A4
chmod 600 /opt/deskanion-erp/secrets/backup-identity.txt
```
**Never** put `backup-identity.txt` on production.

### G8. Check
```bash
bash deploy/server/erp.sh init staging       # production: init production
```
**Done when:** it ends with `PASS: staging server is ready for: erp.sh deploy TAG`. If it says `Still needed in …: origin.pem …`, that file is missing or empty.

---

## H. First release on staging (about 1 hour, mostly waiting)

```bash
cd /opt/deskanion-erp/erp-platform
bash deploy/server/erp.sh build latest            # first build 20-40 min, later builds a few minutes; prints the release name, e.g. 2026.11.29-1
bash deploy/server/erp.sh deploy 2026.11.29-1     # the name build printed; starts everything; ends with PASS
bash deploy/server/erp.sh admin-site              # the admin panel, stg-admin.deskanion.com
bash deploy/server/erp.sh mail                    # email settings to every site (deploy also does it)
```
**Why a build only on staging:** the image is made once, tested on staging, and production later downloads that exact image, so production runs exactly what was tested.

**What the build prints at the end** (our first one, 2026-11-29): the version of every app inside the image, then the upload, then the name:
```
erp_control v0.1.1
erp_core v0.1.0
erp_mandi v0.1.0
erpnext v16.50.0
frappe v16.51.1
… Pushed
PASS: built ghcr.io/vkm-dev/deskanion-erp:2026.11.29-1 and pushed.
Next: bash deploy/server/erp.sh deploy 2026.11.29-1
```
Check the versions are the ones you released. **Write the name down** (`2026.11.29-1`): production deploys the same name.

**What `admin-site` prints:** `1/3 site stg-admin.deskanion.com · created with erp_control only`, `2/3 settings · email: every site sends as support@deskanion.com via smtp-relay.brevo.com`, `3/3 check`. If step 3 says *"not answering yet"*, the panel exists but the browser cannot reach it yet: see "Site does not open" below.

**Site does not open (Cloudflare page "Browser Working · Cloudflare Working · Host Error", error 521/522).** Cloudflare cannot reach the server. On the server:
```bash
curl -s https://checkip.amazonaws.com                                     # the server's real IP
bash deploy/server/erp.sh status                                          # every container Up?
sudo iptables -L INPUT -n --line-numbers | grep -E "443|REJECT"           # ACCEPT 443 above REJECT?
curl -sk -o /dev/null -w "local HTTPS: %{http_code}\n" --resolve stg-admin.deskanion.com:443:127.0.0.1 https://stg-admin.deskanion.com/
```
| Result | Means | Fix |
|---|---|---|
| IP differs from the Cloudflare A record | the record still has the old, temporary IP | edit the record to the reserved IP (part D3) |
| `caddy` shows **Restarting** | the HTTPS door crashes; `erp.sh logs caddy \| tail -15` says why | *"failed to find any PEM data"* = certificate files broken (quote marks): G4 check and fix |
| no `ACCEPT … dpt:443` line above REJECT | the server's own firewall blocks HTTPS | run `server-setup.sh` again |
| local HTTPS `000` but Caddy Up | nginx/frontend not ready | wait a minute; `erp.sh logs frontend` |
| local HTTPS 200/301/302/403, still 522 | Oracle security list | part C: the 443 ingress rule |

Then (step 12) lock the staging panel with Cloudflare Access (P3), and sign in at `https://stg-admin.deskanion.com` as **Administrator** with `ADMIN_PASSWORD` from `server.env` (`grep ADMIN_PASSWORD /opt/deskanion-erp/secrets/server.env`; never paste it in chat).

**Make the test shop in the panel** (step 13; first done 2026-11-29):
1. **Cloudflare DNS:** an A record `stg-demo` → STAGING_IP, 🟠 Proxied (production needs none: `*` covers every shop).
2. Panel → **Shops → Clients → New**: address name `demo`, shop name "Demo Mandi", short code `DM`, plan **Free trial**, **Sells** (Vegetables and fruits / Vegetables only / Fruits only), owner name, city, owner email = **your own** email → **Save**.
3. Then click the black **Create shop** button (top right). **Save only stores the client card**; the badge then says *"Not created yet"* and the address answers *"stg-demo.deskanion.com does not exist"*. Example: writing a new customer in the register is not the same as handing over the shop keys.
4. **Create shop** queues the work; a background worker builds the shop in **1–3 minutes** (database, company, Mandi screens, ready items, the Owner sign-in, the welcome email). Create refuses a client card without a real owner email. Watch **History → Tenant Action** on the page or **Action log** (left menu): *waiting → running → done*. *failed* shows the step that broke; *waiting* for more than 5 minutes: `erp.sh status` (queue-long Up?) and `erp.sh check`.
5. Refresh: the badge changes from *Not created yet*. The owner email gets **"Your shop … is ready: set your password"** from support@: shop address, sign-in, and a **Set your password** link (works once, for 3 days). No password is ever in a mail, and the panel keeps none.
6. Open the link (on a phone too) → set a password → sign in with **the owner email** → `/desk/shop-today` → **Staff** → add a test cashier (no email: you see `cashier.stg-demo@deskanion.com` and a password once) → sign in as the cashier → 2–3 test bills.

**If the welcome mail does not arrive** (spam folder checked): client page → **Owner sign-in → Send set-password link again**. Still nothing (wrong address, mail down): **Owner sign-in → Make new Owner password**, then **Show new Owner password (once)**: read it to the owner on a call (never by mail or WhatsApp); the panel forgets it as you open it, and the viewing is logged. Both buttons sign the Owner out everywhere.

**Staff (T-073):** the Owner adds staff in the shop (**Shop menu → Staff**) with one of four roles: Cashier, Stock keeper, Accountant, Rate manager (never Owner or admin). A person **with** an email gets a set-password link. A person **without** one gets a sign-in like `cashier.demo@deskanion.com` (staging `cashier.stg-demo@…`; a second cashier `cashier2.demo@…`) and a password the Owner sees **once**. Nothing is ever delivered to these addresses: Cloudflare's catch-all **Drop** swallows mail to them without a bounce ("Open decisions" #2 below; it must be **enabled**). The Owner also switches staff off (signed out at once, nothing deleted) and makes a new password or link. Every change is in **Who did what**. **Shops made before T-073** keep their 5 old sign-ins (`cashier@SHOP.example.invalid`); they show on the Staff screen and work the same.

**Every new shop gets its own encryption key at creation** (fixed 2026-11-29, erp_control v0.1.2): before, Frappe made a site's key only on the first saved password, and on a server the web process and a worker could each make a different one; the panel then showed *"Failed to decrypt key Tenant.SLUG…"* (troubleshooting table). After the first release with the fix, make a **second** test shop on staging to prove Create works with no popup.

**Two-step sign-in (ADR-056):** new shops start with it **off**: the Owner signs in with the password only. To switch it on for one shop: its panel page → tick **Two-step sign-in for Owner** → **Send changes**. At the next sign-in the Owner gets a QR code by email and from then on types a 6-digit code from a phone authenticator app. It switches on only if the shop has a real owner email and the server can send email; otherwise the result says *"Two-step sign-in NOT switched on: …"*. Once on, it stays on until you untick it: a mail problem never switches it off (example: Brevo settings emptied by mistake, then a pause/resume re-sends the settings; the Owner who already uses the phone app keeps two-step).

**Checks (step 13):** the mail test from E2 d · `bash deploy/server/erp.sh check` · `bash deploy/server/erp.sh check-isolation` (needs two-step off on the test shops) · `bash deploy/server/erp.sh test demo erp_mandi` · a few bills by hand on a phone · offline mode (`erp.sh offline demo on`).

---

## I. First release on production

Only after staging works. Prepare the production server with part G first (step 14).

```bash
cd /opt/deskanion-erp/erp-platform
bash deploy/server/erp.sh deploy 2026.11.29-1     # the SAME tag staging tested; downloaded from ghcr.io
bash deploy/server/erp.sh install-cron            # backups 02:30 + 14:00 IST, hourly check
bash deploy/server/erp.sh admin-site              # the admin panel, admin.deskanion.com
bash deploy/server/erp.sh mail
bash deploy/server/erp.sh backup                  # first backup now; otherwise check says "no backup in the last 15 hours"
bash deploy/server/erp.sh check                   # must end with PASS: all good.
bash deploy/server/erp.sh two-step admin on       # two-step for YOUR panel sign-in (it holds every shop's passwords)
```
If the release is already installed (a re-run after a STOP), deploy only checks the containers and stops; the lines after it still have to be run (DEPLOYMENT-LOG D-32). The panel password: user `Administrator`, `grep '^ADMIN_PASSWORD=' /opt/deskanion-erp/secrets/server.env` (Q-16). **Cloudflare Access needs its own application for `admin`**, the staging one covers only `stg-admin` (D-34).

**Production test (our first, 2026-11-29, shop `demo`, made-up data, kept for showing traders):** create it in the panel → open `demo.deskanion.com` → Owner login → **Today's rates** for 2 items (without a rate the bill screen shows no item list, D-35) → a bill → PDF with the Hindi name → email the bill to yourself → panel **Check health** → `erp.sh backup` → `check` PASS.

Then part P on production (Cloudflare Access, plans, Turnstile if sign-up is on) and part L (alerts). Then the first real shop **in the panel**: **Shops → Clients → New** (address name `sharma-jaipur`, shop name, short code, plan, **Sells**, owner phone and the trader's **real owner email**) → Save → **Create shop**. Then `bash deploy/server/erp.sh backup` (first backup; check the off-server copy exists).

The shop opens at **https://sharma-jaipur.deskanion.com** (the `*` record covers it). **Create** does everything; nothing is set up by hand in the shop:

- company, financial year, Walk-in customer, Cash + UPI, mandi tax account and starting rate;
- the ready-made Vegetables/Fruits items (only what **Sells** says is switched on), with Hindi names and search words;
- only the Owner sign-in (the **owner email** from the client page) and a welcome email with a set-password link; the Owner adds staff in **Staff** (part H). No passwords are kept in the panel;
- the plan's features and limits. **Two-step for the Owner is off** unless you tick it (see part H).

The trader still enters, in the shop: **Today's rates** (the Counter bills only items with a rate), opening khata balances (**Opening khata**), and the mandi tax rate if it is not the starting 6 % (**Shop settings**).

---
