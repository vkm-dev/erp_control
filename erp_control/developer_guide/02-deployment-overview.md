<!-- changed: 2026-12-15 · part: Servers and releases -->
# Deployment: start here, why, secrets and the picture

Status: written 2026-11-26; admin panel (part P) 2026-11-27; 2026-11-28/29 rewritten while doing the real first deployment: Deskanion names, own Oracle account, 4 GB / 8 GB servers, Brevo + Cloudflare email, every screen as it really looks in the 2026 Oracle, Cloudflare, Brevo and GitHub consoles, and a **What / Why / Done when** for each step (ADR-055, ADR-056). Scripts are in `deploy/server/`. Decisions: ADR-051 (hosting, pods, domains), ADR-052 (ARM64 on Oracle, two servers), ADR-053 (admin panel), ADR-055 (names, accounts, sizes, email), ADR-056 (shop two-step off by default).
Want an AI helper to walk you through it? Give Antigravity `docs/ANTIGRAVITY-DEPLOY.md`.
**Every problem and question met while deploying** (exact error, why, fix, prevention) is in `docs/DEPLOYMENT-LOG.md`. Search it for the error text first; add a new entry for anything new.

> **Shops are made only in the admin panel** (`admin.deskanion.com` → Shops, part P). Decided 2026-11-27 (ADR-053).
> `erp.sh new-shop` still exists but is an **emergency fallback** for when the panel itself cannot run. You can forget it otherwise.

**How to read this guide.** Every step says **What** you do, **Why** it is needed, and **Done when** (how you know it worked). Screens are described as they looked on 2026-11-28/29. If a screen differs, the *Why* tells you what you are looking for. Never paste a password, token or key into chat, Git or a document: only into the place this guide names, and into your password manager.

---

## Start here: the whole first deployment, in order

Tick each step. **Where** = which screen. **Part** = the section below with the full details.

| ✓ | # | Where | Do | Why | Part | Done when |
|---|---|---|---|---|---|---|
| ☐ | 1 | Mac | (Optional) rehearse on the Mac, `docs/MAC-REHEARSAL.md` | finds problems where they are harmless. Skipped for the first deployment (user, 2026-11-29): staging plays that role | — | its results table is all PASS |
| ☐ | 2 | Mac + GitHub | Code committed, pushed and tagged; 3 GitHub tokens; SSH key; backup key pair | servers can only install code that is on GitHub, and need keys to log in, download and encrypt | A | tags on GitHub; tokens + keys in the password manager |
| ☐ | 3 | Oracle | Account check: Pay As You Go, home region, ₹500 budget alert | free servers only in the home region; PAYG stops "idle" reclaim; the alert warns of any cost | B | Billing says Pay As You Go; budget listed |
| ☐ | 4 | Oracle | Network `deskanion-erp-vcn` + open port 443 | the servers need a private network with internet access, and HTTPS must be allowed in | C | 4 ingress rules incl. TCP 443 |
| ☐ | 5 | Oracle | Two servers, fixed IPs, weekly disk backup (production only) | staging tests every version; production holds real shops | D | both Running; `ssh ubuntu@IP` works with the fixed IP |
| ☐ | 6 | Cloudflare | DNS records, HTTPS settings, Origin Certificate | shop addresses point to the servers; traffic is encrypted end to end | E | 3 A records (orange cloud); certificate saved |
| ☐ | 7 | Cloudflare | Email Routing: `support@` and `billing@` → your Gmail | people and services can write to you at your own domain | E2 a | a test mail to support@ arrives in Gmail |
| ☐ | 8 | Brevo + Cloudflare | Brevo: domain authenticated, sender, SMTP key | the ERP can send login, reset and sign-up emails that land in the inbox | E2 b | Brevo shows "Authenticated"; SMTP key saved |
| ☐ | 9 | Oracle | Backup buckets, delete rules, access key, namespace | nightly backups are kept off the server, encrypted, and old ones deleted automatically | F | 2 buckets; 6 rules; key + namespace saved |
| ☐ | 10 | Staging server | Prepare the staging server | installs Docker, firewall, settings, certificate, email, backup keys | G | `erp.sh init staging` ends with PASS |
| ☐ | 11 | Staging server | `erp.sh build latest` (prints the release name), deploy that name, admin panel, email | makes the release image and starts the ERP on staging | H | each command ends with PASS / OK |
| ☐ | 12 | Cloudflare | Lock the staging panel (Access); Turnstile if sign-up is on | only you may open the panel | P3, P4 | `stg-admin…/desk` asks for the Cloudflare login |
| ☐ | 13 | Staging panel | Mail test, demo shop, checks | proves the release works before real shops get it | H, E2 d | mail in the inbox with SPF/DKIM/DMARC PASS; demo shop works on a phone |
| ☐ | 14 | Production server | Prepare like step 10 (production settings, public backup key only) | same setup, but production can never open backups or upload images | G, K | `erp.sh init production` ends with PASS |
| ☐ | 15 | Production server | Deploy the **same tag**, cron, admin panel, email, panel two-step | real shops get exactly what staging tested | I, P | PASS / OK; `cat /etc/cron.d/deskanion-erp` shows the jobs |
| ☐ | 16 | Cloudflare + healthchecks.io | Lock the production panel; alerts | the panel can read every shop's passwords; you hear about failed backups | P3, P4, L | both health checks green the next day |
| ☐ | 17 | Production panel | Plans, first real shop, first backup | the business starts | I | shop opens; backup listed in the bucket |
| ☐ | 18 | You | Security checklist | last check before real money data | M | every box ticked |

After that, every new version follows part J (staging first, then production), and recovery follows part K.

**Words used here:** *Mac* = your laptop's Terminal. *Server* = a Terminal after `ssh ubuntu@IP` (prompt `ubuntu@deskanion-erp-…:~$`). *TAG* = the release name you choose, today's date + a number, e.g. `2026.12.01-1`. *SLUG* = a shop's address name, e.g. `sharma-jaipur`. *Password manager* = wherever you keep secrets safely (not a chat, not a notes file in Git).

---

## Why we did it this way, with examples

Each decision below has a short reason and an everyday example. The steps refer back here.

| Decision | Why | Example |
|---|---|---|
| **Two servers: staging + production** | a new version is tried where a mistake costs nothing | A shop owner tests a new billing machine at home before using it on the busy counter. If v0.2 has a bug in the khata, you see it on `stg-demo`, not on Sharma Mandi's real ledger. |
| **Separate Oracle account for the ERP; client sites elsewhere** | one account's problem never hits both businesses | Keeping your shop's cash box and a customer's deposit in different drawers. If a client's test site uses up the free memory or a card payment fails, your SaaS keeps running. |
| **Client's live site in the client's own account** | the client owns its bills and data | A tenant puts the electricity bill in their own name; when the contract ends, nothing has to be moved out of your account. |
| **Pay As You Go, ₹0 inside the limits** | Oracle stops taking back "idle" free servers | A rented shop marked "unused" gets reclaimed by the landlord. At night, when no one bills, the ERP looks idle; on PAYG Oracle does not reclaim it. |
| **₹500 budget alert** | you hear about any cost the same day | A bank SMS for every debit. If someone picks "daily backups for 7 days", you get an email the same day, not a surprise bill next month. |
| **1 OCPU / 4 GB staging, 1 OCPU / 8 GB production** | stays inside the free 12 GB; real shops get more memory | The main counter gets the bigger table; the practice table in the back room is smaller. |
| **Balanced 10 VPU disks** | free and fast enough | Taking a normal bus that already comes every 5 minutes instead of paying for a private cab. |
| **Fixed (reserved) IP** | the address must never change | Your shop's address on every visiting card. If the street number changed, Cloudflare would send customers to someone else's door. |
| **Weekly disk backup on production only** | a safety net for the whole server; staging is rebuilt from this guide | Insurance on the shop building, not on the practice room. 2 backups at a time = inside the 5 free ones, so ₹0. |
| **Nightly `erp.sh backup`, encrypted, off the server** | each shop can be restored alone, even if the server is lost | A copy of the ledger kept at home, in a locked box. If one trader's data is wrong, only his shop goes back to last night; the others are untouched. |
| **Public key on servers, private key only on your Mac** | backups can be locked by the server but opened only by you | A letterbox: anyone can drop a letter in (public key), only you hold the key to open it. A thief on production can lock new backups, but never read old ones. |
| **Lifecycle delete rules on the bucket** | old backups are removed automatically, so storage stays free | Throwing out last year's newspapers every month so the cupboard never overflows. |
| **Auto-tiering off** | reading a backup back from the cheap tier costs money | A cheap locker that charges each time you open it: bad for the day you need a restore in a hurry. |
| **Cloudflare in front (orange cloud)** | free HTTPS, hides the server, blocks attacks | A security guard at the gate: visitors talk to the guard, never see the back door. |
| **Origin Certificate + Full (strict)** | the Cloudflare → server leg is encrypted too | Sealing the envelope both from the customer to the post office and from the post office to your shop. |
| **Port 443 open, 3306/6379 never** | only the HTTPS door is open to the internet | The shop's front door is open; the safe room (database) has no outside door. |
| **Cloudflare Email Routing for support@** | free inbox at your own domain, delivered to Gmail | A PO box with your shop's name that forwards to your home. |
| **Brevo for sending** | the ERP needs a trusted sender; Oracle blocks mail servers | A courier company with a good reputation: letters sent through it reach the inbox, not spam. |
| **Exactly one SPF record** | two SPF records make all mail fail | Two different "authorised signatories" lists at the bank: the bank rejects every cheque. Edit the one list. |
| **DKIM ("Authenticated") and DMARC** | Gmail checks the mail really comes from you | A company stamp and a published rule "reject letters without our stamp". Gmail and Yahoo require it since 2024. |
| **Send from support@, not no-reply@** | replies are not lost | A trader answers the "your shop is ready" mail with a question; it reaches your Gmail. |
| **Catch-all disabled** | mail to random addresses is dropped | Spam to `xyz123@deskanion.com` never reaches you. |
| **Tokens instead of your GitHub password** | a token can do one job and can be cancelled alone | A spare key that opens only the store room, not your house. If it leaks, you cancel that one key. |
| **Read-only packages token on production** | a broken-into server cannot plant a fake release | The branch office may collect stock from the warehouse but can never put new boxes into it. |
| **Release tags (v0.1.0)** | every server installs one exact, unchanging version | A sealed, dated box of mangoes. Staging tested box "v0.1.0", so production gets exactly that box. A fix becomes box "v0.1.1"; old boxes never change. |
| **Data in external Docker volumes, not in containers** | containers are replaced on every deploy; data must survive that | The cashier (container) can change every day; the ledger (volume) stays in the safe. See "How the database works" |
| **Image built in two layers: Frappe + ERPNext, then our apps** | Docker reuses every layer up to the first one whose inputs changed; ERPNext rarely changes, our apps often | Like a thali where the rice and dal are cooked once and kept warm; only the changed sabzi is made fresh. A release that only changes erp_mandi skips the 20-minute Frappe/ERPNext part and adds only the few MB our apps changed (D-39), so it builds and uploads in a few minutes instead of copying ~2 GB. A new release name with the same app versions comes entirely from the cache. `build` and `deploy` also remove old release images, so the disk does not fill up. Kept: the running release, the last release marked good (`erp.sh mark-good`, after testing) and the good one before it, which is the rollback target. A broken release is removed once a fixed one is marked good. `KEEP_IMAGES` in server.env adds newest releases; `rollback` downloads a removed image again from ghcr.io |
| **Build once on staging, production downloads it** | production runs exactly what was tested | The sample a customer approved is the same batch that is delivered. |
| **Swap and the build on staging** | image builds need extra memory for a short time | A folding table you open only on stock-taking day. |
| **Waiting for Ubuntu's updates (dpkg lock)** | only one installer may run at a time | A new phone installs its own updates first; installing an app at the same moment says "busy". Wait, then continue. |
| **Shop two-step off by default (ADR-056)** | less friction for traders; switch it on per shop when wanted | Like an OTP for a bank login: you offer it, the trader decides. |
| **Two-step, once on, never switched off by a mail problem** | a broken email setting must not weaken sign-in | Ramesh already uses the phone app. Someone empties the Brevo settings by mistake and the shop is paused and resumed: his two-step stays on. |
| **Panel two-step + Cloudflare Access stay on** | the panel holds every shop's passwords | The manager's office key is never left at the counter. |
| **Every site gets its encryption key at creation** | Frappe made the key only on first use; two programs (web + worker) could each make a different one, and a saved password became unreadable | Two people each fitting a new lock on the same safe at the same moment: one key no longer opens it. Now the lock is fitted once, when the safe is delivered |
| **`smtp_no_ehlo_after_auth` for Brevo** | Frappe 16 greets the mail server again after logging in, and Brevo then forgets the login | Showing your pass at the gate, then asking "who am I?" again, so the guard asks for the pass once more |
| **Only the Owner is made; the Owner adds staff (T-073)** | no unused accounts and no password in any email; the trader decides who gets in | The landlord hands the owner the master key by appointment (set-password link); the owner cuts keys for his own workers |
| **Staff without email sign in as `cashier.SHOP@deskanion.com`** | catch-all **Drop** swallows mail to it, so nothing bounces and nothing reaches a stranger | A name badge "Cashier, Demo Mandi": it opens the counter, but no post is ever delivered to it |
| **Cloudflare Access + One-time PIN in front of the panel** | the panel can read every shop's passwords | The guard at the gate checks your ID (email code) before you reach the office door (ERP login) |
| **Shops made only in the panel** | billing, pause, limits and health all need the panel's record | Registering every new customer in the register, not just giving them goods. |

---

## Every secret you will create, and where it is used

Keep this table next to you. Save each item in your password manager **the moment it is shown**: several are shown only once.

| # | Secret | Made in | Looks like | Used where | Shown only once? |
|---|---|---|---|---|---|
| 1 | SSH private key (you already have it: `~/.ssh/id_ed25519`) | your Mac | file | your Mac only; its `.pub` half is pasted into Oracle (D) | no |
| 2 | GitHub **deskanion-erp-read** (fine-grained) | A3 | `github_pat_…` | pasted at git's `Password for 'https://vkm-dev@github.com':` when cloning on **both** servers (G1); written into `apps.json` on **staging** (G6) | yes (Regenerate makes a new one) |
| 3 | GitHub **deskanion-erp-packages-write** (classic) | A3 | `ghp_…` | `docker login ghcr.io -u vkm-dev` on **staging** (G5) | yes |
| 4 | GitHub **deskanion-erp-packages-read** (classic) | A3 | `ghp_…` | `docker login ghcr.io -u vkm-dev` on **production** (G5) | yes |
| 5 | Backup **public** key | A4 | `age1…` (one line) | `backup-recipient.txt` on **both** servers (G7) | no (it is inside the file) |
| 6 | Backup **private** key | A4 | file `backup-identity.txt`, line `AGE-SECRET-KEY-1…` | Mac `.private/`, password manager, and **staging only** (G7). Lose it = no backup can ever be opened | no, but never lose it |
| 7 | Cloudflare **Origin Certificate** + **Private Key** | E4 | two text blocks | `origin.pem` and `origin.key` on **both** servers (G4) | the Private Key: yes |
| 8 | Brevo **SMTP login** + **SMTP key** | E2 b | `xxxx@smtp-brevo.com` + key | `SMTP_LOGIN` / `SMTP_PASSWORD` in `server.env` on **both** servers (G3) | the key: yes |
| 9 | Oracle **Access key** + **Secret key** | F4 | two long codes | `rclone.conf` on **both** servers (G7) | the Secret: yes |
| 10 | Oracle **namespace** | F5 | short word, ours is `bmqwqnnk1xin` | `rclone.conf` endpoint (G7) | no |
| 11 | `DB_PASSWORD`, `ADMIN_PASSWORD` | made by `erp.sh init` (G3) | random | inside `server.env` only; ADMIN_PASSWORD signs in to the panel (P1) | no (in the file) |

---

## The picture

```
Shop phone/PC ──https──► Cloudflare (DNS + HTTPS, free) ──► Oracle VM (Mumbai)
                                                            Caddy :443 ─► nginx ─► Frappe
                                                            MariaDB · Redis · workers · scheduler
Production VM: sharma-jaipur.deskanion.com, admin.deskanion.com   (real shops + the admin panel)
Staging VM:    stg-demo.deskanion.com, stg-admin.deskanion.com    (test copy; every new version goes here first)
```

| | Staging | Production |
|---|---|---|
| Oracle shape | `VM.Standard.A1.Flex`, 1 OCPU, **4 GB**, Ubuntu 24.04 (aarch64) | `VM.Standard.A1.Flex`, 1 OCPU, **8 GB**, Ubuntu 24.04 (aarch64) |
| Disk | 50 GB boot volume, 10 VPU (Balanced) | 100 GB boot volume, 10 VPU (Balanced) |
| Weekly whole-disk backup | no (rebuilt from this guide in an hour if lost) | yes, keep 2 weeks |
| What it holds | demo shop, short-lived copies of production for rehearsals | real shops |
| Builds the release image | yes | no (pulls the image staging tested) |
| GitHub packages token | write | read only |
| Backup key | public + private (to rehearse with production copies) | public only |

**Cost: ₹0 a month.** Both servers together use exactly Oracle's Always Free Ampere allowance: 2 OCPU, 12 GB memory, 150 GB of the free 200 GB disk, 2 of the 5 free volume backups, and Object Storage under the free 20 GB. **Oracle changed the free tier on 15 June 2026** to 2 OCPU and 12 GB in total (1,500 OCPU-hours and 9,000 GB-hours a month); older guides that say 4 OCPU / 24 GB are out of date.

**Accounts (ADR-055).** One Oracle account is used **only for Deskanion ERP**, so the ERP gets the whole free allowance. Client website projects are kept apart: their test sites run in a separate Oracle account (client testing only), and each client's live site runs in the **client's own** Oracle account. Never put a client project in the ERP account, and never ERP shops in the client-testing account. Why: one account's billing problem or mistake must never take down both your SaaS and a client's shop, and a client owns their own data and bills.

**Why staging has less memory:** production runs every real shop, so it gets 8 GB. Staging only holds the demo shop and short-lived copies, so 4 GB plus 4 GB swap is enough. Staging also builds the release image; if a build ever stops with "out of memory" or "Killed", run `bash deploy/server/erp.sh down` on staging, build again, then `erp.sh up`.

**Data never lives in a container.** Shops' databases and files are in Docker volumes marked `external`, which Docker Compose cannot delete. Every upgrade takes a checked backup first and puts shops in maintenance mode while it runs. Every night the backup is also copied, encrypted, to Oracle Object Storage.

---

## How the database works, and why it is safe in Docker

**In one line:** the database program (MariaDB) runs in a container, but the **data itself lives on the server's disk** in a protected storage area (a Docker *volume*), so containers can be stopped, replaced or upgraded without touching a single bill.

| Piece | What it is | Example |
|---|---|---|
| **MariaDB container** | the database *program*, at a pinned version (`MARIADB_IMAGE` in `versions.env`) | the cashier who reads and writes the ledger |
| **Volume `deskanion-erp_db-data`** | the database *files* on the server's disk, mounted into the container | the ledger book itself, kept in the shop's safe |
| **One database per shop** | every shop (and the admin panel) is its own Frappe *site* with its own database and its own password | each trader has a separate ledger book; Sharma Mandi can never see Gupta Fruits' pages |
| **Volume `deskanion-erp_sites`** | each shop's settings, uploaded files and attachments | the folder of receipts next to each ledger |
| **Redis** | short-term memory for speed and the job queue (`deskanion-erp_redis-queue-data`) | the cashier's notepad; losing it loses no accounts |

**Why the data is safe with Docker:**

| Risk | What protects you | Example |
|---|---|---|
| A container crashes or is replaced on every deploy | containers hold **no data**; the new MariaDB container opens the same volume | replacing a cashier does not burn the ledger: the new cashier opens the same book |
| Someone runs `docker compose down -v` (deletes volumes) | all data volumes are marked **external**: Docker Compose never deletes them, not even with `-v` | the safe is bolted to the floor; the cleaner can empty the room but not carry the safe out |
| An upgrade breaks something | every `deploy` first puts shops in **maintenance mode**, takes a **checked backup** of every shop and copies it off-server; `erp.sh rollback --restore-data` puts it back | a photocopy of every ledger is made before the accountant changes the format |
| The database version changes by itself | `MARIADB_AUTO_UPGRADE=0` and a pinned image digest: MariaDB changes only when *you* change `versions.env`, tested on staging first | the bank does not silently swap your account to a new system overnight |
| One shop's data is wrong | each shop is backed up **separately**; `erp.sh restore SLUG …` puts back only that shop (with a safety copy first) | only Sharma's ledger goes back to last night; Gupta's bills from today stay |
| The whole server is lost | the nightly backup is **encrypted** and copied to Oracle Object Storage (off the server), plus the weekly whole-disk backup | the photocopies are kept at home, in a locked box |
| A backup is broken and nobody knows | every backup is **verified** right after it is made (the database dump is read to the end; files and config must be present) and the monthly restore drill opens one | checking that the photocopy is readable before relying on it |
| The database is reachable from the internet | port 3306 is never opened (part C); only the ERP's own containers on the private Docker network can talk to MariaDB | the safe room has no outside door |
| Hindi text or symbols get garbled | MariaDB runs with `utf8mb4` (full Unicode, incl. Hindi and ₹) | the ledger is printed in a script that has every letter |
| The database runs short of memory | `DB_BUFFER_POOL` (1G staging, 2G production) keeps the busiest data in memory | the most-used pages stay open on the desk |

**How a backup works:** `erp.sh backup` (02:30 and 14:00 IST every day, and before every deploy and restore) asks Frappe to write each shop's database as a compressed SQL file plus its files and settings. The database copy is consistent (taken in one transaction) while shops keep working. The script checks it, encrypts it with your public key and uploads it to the bucket; old copies are deleted by the bucket's rules (part F).

**The one honest limit:** backups run **twice a day**, 02:30 and 14:00 IST (since 2026-12-03; plus before every deploy). If the server's disk were destroyed at 6 pm, the newest off-server copy is from 14:00, so the bills of those 4 hours could need re-entering (at most about 12 hours, never a whole day). Restoring to the exact minute would need MariaDB "binary logs": decide that only if shops need it.

---
