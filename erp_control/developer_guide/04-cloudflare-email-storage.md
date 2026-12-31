<!-- changed: 2026-12-31 · part: Servers and releases -->
# E–F. Cloudflare, email and backup storage

## E. Cloudflare: addresses and HTTPS (20 minutes, once)

**Why Cloudflare:** free DNS (turns `sharma-jaipur.deskanion.com` into the server's IP), free HTTPS certificates for visitors, and protection: the servers only accept traffic that came through Cloudflare.

1. **The domain.** deskanion.com was **bought on Cloudflare**, so it is already on Cloudflare: no nameserver change and no waiting. (A domain bought elsewhere: Add a domain → Free plan → change the nameservers at the seller to the two Cloudflare gives, wait until **Active**.) **Check:** dash.cloudflare.com → deskanion.com shows **Active**.
2. **DNS records.** deskanion.com → **DNS → Records → + Add record**, TTL Auto, **Save** after each:

   | Type | Name | IPv4 address | Proxy status | Why |
   |---|---|---|---|---|
   | A | `*` | PRODUCTION_IP | 🟠 Proxied | one record covers every production shop **and** `admin.deskanion.com` |
   | A | `stg-admin` | STAGING_IP | 🟠 Proxied | the staging panel; a named record always wins over `*` |
   | A | `stg-demo` | STAGING_IP | 🟠 Proxied | the staging test shop; add one `stg-SLUG` record for each staging shop |

   Proxied (orange cloud) = traffic goes through Cloudflare, so the server's IP stays hidden and HTTPS works.
   Plain `deskanion.com` and `www` are **not** ERP records: since 2026-12-31 they belong to the website (Cloudflare Pages project `deskanion-site`, made under its **Custom domains**, see Q. The website). Leave them out of this table and never point them at the servers. (Before the website, Cloudflare showed "Visitors cannot reach deskanion.com": `*` covers every sub-address but not plain `deskanion.com`.)
3. **HTTPS settings.** **SSL/TLS → Overview → Full (strict)**; **SSL/TLS → Edge Certificates → Always Use HTTPS: On**. **Why:** traffic is encrypted both from the visitor to Cloudflare and from Cloudflare to your server, and plain http is redirected. (These are in the **domain's** menu, not on the Email pages.)
4. **Origin Certificate.** **SSL/TLS → Origin Server → Create Certificate** → RSA, hostnames `*.deskanion.com` and `deskanion.com`, validity 15 years → **Create**. **Why:** the server needs a certificate that Cloudflare trusts for the Cloudflare → server leg. Save both blocks, **Origin Certificate** and **Private Key**, in the password manager **now**: the Private Key is shown only once. They go onto both servers in G4.

**Done when:** domain Active, the 3 A records listed with an orange cloud, Full (strict) on, both certificate blocks saved.

---

## E2. Email: an inbox and a sender (30 minutes, once)

**Why two services (ADR-055).** Two different jobs:

| Job | Service | Cost | Upgrade later |
|---|---|---|---|
| Mail people **send to you** at `support@` / `billing@deskanion.com` | **Cloudflare Email Routing** → your Gmail | free | Zoho Mail Lite (about ₹60 a user a month) when you must reply *as* support@: change only the MX records |
| Mail the ERP **sends** (new shop logins, sign-up codes, two-step QR codes, password resets, reminders) | **Brevo** over SMTP | free, 300 mails a day | Brevo paid plan (nothing changes), or ZeptoMail / Amazon SES (change only the `SMTP_*` lines) |

Cloudflare Email Routing cannot send; Zoho's free plan has no SMTP; Cloudflare's "Email Sending (Beta)" works through Workers, not the SMTP the ERP uses. Oracle blocks port 25: never run a mail server on a VM.

### E2 a. Inbox: Cloudflare Email Routing
Screens as of 2026-11-29 (account level, left menu **Compute → Email Service → Email Routing**):

1. **+ Onboard Domain** → choose **deskanion.com** → **Add records and enable**. **Why:** Cloudflare adds the **MX** records (where mail for your domain is delivered) and an **SPF** record (which servers may send as you). The overview then shows *Routing status: Enabled* and *DNS records: Locked*.
2. **Destination addresses** → **Add destination address** → your Gmail → open the Cloudflare mail in Gmail → **Verify email address**. It must show **Verified**. **Why:** Cloudflare forwards only to addresses you proved are yours.
3. **Routing rules** tab → **+ Create routing rule**: custom address `support` · action **Send to an email** · destination your Gmail → **Save**. Again for `billing`.
4. Leave **Catch-all** **Disabled** (action Drop). **Why:** mail to any other address (random@…) is dropped, which keeps spam out.
5. **Test:** from another account (not that Gmail) send a mail to `support@deskanion.com`. It arrives in Gmail within a minute; the **Activity log** tab shows it.

**Done when:** support@ and billing@ are listed as active rules and the test mail arrived.

### E2 b. Sender: Brevo
1. **Sign up** at brevo.com with `support@deskanion.com` (the verification mail reaches Gmail through E2 a). Company **Deskanion**, India, **Free** plan.
2. **Settings → Senders, domains, IPs → Domains → Add a new domain** `deskanion.com`:
   - Step *Branded subdomain (optional)*: **leave empty → Continue** (if it refuses empty, type `em`). **Why:** it only rebrands tracking links in marketing mails; the ERP's mails do not need it. The list later shows "Not branded": ignore it.
   - Step *Setup method*: choose the automatic **Cloudflare** option if offered (log in, allow), else **Manual** and copy each record into Cloudflare DNS with **DNS only (grey cloud)**. **Why grey:** mail records must not go through Cloudflare's proxy.
   - Wait until the domain shows **Authenticated**.
3. **Keep exactly one SPF record.** Cloudflare DNS → search `spf1`: there must be **one** TXT record for deskanion.com. Ours is `v=spf1 include:_spf.mx.cloudflare.net ~all`: **leave it as is**. **Why:** two SPF records make mail fail everywhere. Brevo does not need to be in SPF: it signs every mail with your domain's **DKIM** key (that is what "Authenticated" means), and DKIM is what Gmail checks. If Brevo ever insists on SPF, edit the same record to `v=spf1 include:_spf.mx.cloudflare.net include:spf.brevo.com ~all`; never add a second one.
4. **DMARC.** Search `_dmarc`: a TXT record must exist (ours does). If missing: Type TXT, name `_dmarc`, content `v=DMARC1; p=none; rua=mailto:support@deskanion.com`. **Why:** tells Gmail/Yahoo/Microsoft what to do with mail that fails the checks; their 2024 rules require it. After a few clean weeks, change `p=none` to `p=quarantine`.
5. **Sender.** Senders tab shows **Deskanion <support@deskanion.com> · Verified**, DKIM deskanion.com ✅, *DMARC is configured* ✅, and the banner *"compliant with Google, Yahoo, and Microsoft's new requirements"*. **We send from support@** (not no-reply@): if a trader replies to an ERP mail, the reply reaches your Gmail. (Optional later: add `no-reply@` as a sender and change `SMTP_FROM`.)
6. **SMTP key.** **Settings → SMTP & API → SMTP** tab. Note: server `smtp-relay.brevo.com`, port `587`, **Login** (like `xxxx@smtp-brevo.com`). **Generate a new SMTP key** → name `deskanion-erp` → copy into the password manager at once (shown only once).

**Done when:** Brevo shows deskanion.com **Authenticated**, the sender is Verified, and the SMTP login + key are saved.

### E2 c. On each server (done in G3)
```bash
SMTP_SERVER=smtp-relay.brevo.com
SMTP_PORT=587
SMTP_LOGIN=<login from Brevo's SMTP page>
SMTP_PASSWORD=<the SMTP key>
SMTP_FROM=support@deskanion.com
SMTP_SENDER_NAME=Deskanion
```
`erp.sh mail` (also run by deploy and admin-site) writes these for **every site** on the server: server, port, STARTTLS, login, From address, the password (passed in a way that never shows in `ps`), the sender name "Deskanion" (Frappe would otherwise show "Frappe"), and "always send from this address" (otherwise Frappe could put a user's own address in From, which Gmail rejects). It also sets Frappe's `smtp_no_ehlo_after_auth`: Frappe 16 repeats the SMTP greeting (EHLO) right after logging in, and Brevo then forgets the login and refuses every mail with *"502 5.7.0 Please authenticate first"* (found on staging 2026-11-29; like showing your pass at the gate and then saying "hello, who am I?" again, so the guard asks for the pass once more). Both servers can use the same key; staging mutes mail on production copies.

### E2 d. Check (step 13)
Send a test mail from the server (put your own address; `True` with a capital T, the settings are read as Python):
```bash
bash deploy/server/erp.sh bench stg-admin.deskanion.com execute frappe.sendmail --kwargs '{"recipients": "YOUR_GMAIL", "subject": "Deskanion test mail", "message": "If you can read this in the inbox, server email works.", "now": True}'
```
(`erp.sh bench` takes the site name first, without `--site`. On production use `admin.deskanion.com`.) No output = sent. The mail must reach the **inbox, not spam**, from **Deskanion <support@deskanion.com>**. In Gmail, **⋮ → Show original** must say SPF, DKIM and DMARC **PASS**. Later, in the panel: any user → **Reset password** should arrive the same way.

**If it fails**, find out which part is wrong (no password is shown):
```bash
grep -E '^SMTP_(SERVER|PORT|LOGIN|FROM)=' /opt/deskanion-erp/secrets/server.env
grep '^SMTP_PASSWORD=' /opt/deskanion-erp/secrets/server.env | awk -F= '{print "SMTP_PASSWORD length:", length($2)}'
docker exec -i deskanion-erp-backend-1 bash -c 'cd /home/frappe/frappe-bench && bench --site stg-admin.deskanion.com console 2>&1' <<'PY' | grep RESULT
exec("from frappe.email.doctype.email_account.email_account import EmailAccount\ntry:\n    EmailAccount.find_outgoing(match_by_email='support@deskanion.com').get_smtp_server().session\n    print('RESULT Brevo login OK')\nexcept Exception as e:\n    print('RESULT FAILED:', type(e).__name__, str(e)[:300])", {"frappe": frappe})
PY
```

| Error / result | Means | Fix |
|---|---|---|
| `SMTP_PASSWORD length: 0` | key not in `server.env` | paste the Brevo SMTP key (E2 b6), then `erp.sh mail` |
| `RESULT FAILED: SMTPAuthenticationError` / 535 | wrong login or key | login = the `…@smtp-brevo.com` value, key = the SMTP key (not your Brevo password); new key if lost |
| login OK but sending says **502 5.7.0 Please authenticate first** | Frappe's repeated EHLO (see E2 c) | `bash deploy/server/erp.sh mail` (sets `smtp_no_ehlo_after_auth`); older scripts: `bash deploy/server/erp.sh bench SITE set-config -g -p smtp_no_ehlo_after_auth 1` |
| `NameError: name 'true' is not defined` | `true` typed in small letters | write `True` |
| `No such command: stg-admin…` | `--site` written in the command | `erp.sh bench SITE …` without `--site` |

A shop that wants its own mailbox can still add an Email Account in the shop; it then wins over the server one.

---

## F. Object Storage for off-server backups (15 minutes, once)

**Why:** a backup on the same server is lost with the server. Each night the encrypted backup is copied to Oracle Object Storage ("buckets"), free up to 20 GB.

1. **Buckets.** ☰ → **Storage** → under *Object Storage & Archive Storage* → **Buckets** → Compartment **deskanion (root)** → **Create bucket**: name `deskanion-erp-backups-production`, storage tier **Standard**, encryption Oracle-managed keys → **Create**. Again for `deskanion-erp-backups-staging`.
   Leave **Visibility: Private** (never public) and **Auto-tiering: Disabled** (the infrequent tier charges a fee each time you read a backup back, i.e. during a restore).
2. **Permission to delete old backups.** ☰ → **Identity & Security** → in the left column under **Identity** → **Policies** (not the *Policies* under *Web Application Firewall* or *Zero Trust Packet Routing*: those are other things) → Compartment **deskanion (root)** → **Create Policy**: name `deskanion-erp-lifecycle`, description `Object Storage may delete old backups`, **Show manual editor** on, statement:
   ```
   Allow service objectstorage-ap-mumbai-1 to manage object-family in tenancy
   ```
   → **Create**. **Why:** Oracle's storage service itself must be allowed to delete files for the rules below (Hyderabad: `ap-hyderabad-1`).
3. **Delete rules (production bucket only).** Open **deskanion-erp-backups-production** → the bucket's **Policies** tab (in the 2026 console the rules are here, **not** under *Management*, which only holds pre-authenticated requests and multipart uploads) → **Lifecycle policy rules** → **Create rule**, six times (action **Delete**, target Objects, **Enabled**, *Object name filters → Include prefix*):

   | Name | Prefix | Delete after | Why |
   |---|---|---|---|
   | `daily` | `daily/` | 15 days | two weeks of nightly backups (changed from 35 on 2026-12-03: weekly and monthly cover older days) |
   | `midday` | `midday/` | 7 days | the 14:00 backup; only the newest matters after a crash |
   | `weekly` | `weekly/` | 70 days | ten weeks |
   | `monthly` | `monthly/` | 400 days | more than a year (accounts, audits) |
   | `predeploy` | `predeploy/` | 60 days | the backup taken before each upgrade |
   | `prerestore` | `prerestore/` | 60 days | the safety copy taken before each restore |

   **Why:** without rules the bucket grows forever and leaves the free 20 GB. The staging bucket gets no rules (it only receives copies when you rehearse).
4. **Access key for the servers.** Profile icon (top right) → **My profile** → **Tokens and keys** tab → *Customer secret keys* → **Generate secret key** → name `deskanion-erp-backup` → **Generate** → copy the **Secret key** at once (shown only once) → Close. The list shows the key with a shortened **Access key** (`b0ce10…`): click **⋯ → Copy access key** (or the text) and save the full value. **Why:** the servers upload with these two codes (S3-compatible access). Lost the secret? Tick the row → **Delete**, then generate a new one. Stronger later: a separate user `backup-bot` allowed only these two buckets, with the key on that user.
5. **Namespace.** Shown on any bucket's **Details** tab: *Namespace* `bmqwqnnk1xin`. **Why:** it is part of the storage address in `rclone.conf`.

**Done when:** 2 private buckets, the policy, 5 enabled rules on production, and Access key + Secret key + namespace saved.

---
