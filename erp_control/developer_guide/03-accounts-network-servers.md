<!-- changed: 2026-12-15 · part: Servers and releases -->
# A–D. Code, Oracle account, network and the two servers

## A. Before you start: code, tokens, keys (Mac + GitHub, about 30 minutes)

### A1. Code on GitHub, with release tags
**What:** commit and push the 4 repositories (`erp_core`, `erp_mandi`, `erp_control`, `erp-platform`), then tag the 3 apps.
**Why:** the servers download code only from GitHub. A **tag** is a fixed label on one exact version (like a sealed, dated box): the server builds "v0.1.0" and gets exactly that code, today and in a year. Tags never change; a fix gets the next number.
```bash
git -C ~/Documents/Projects/erp/frappe-bench/apps/erp_core    tag -a v0.1.0 -m "First release" && git -C ~/Documents/Projects/erp/frappe-bench/apps/erp_core    push origin v0.1.0
git -C ~/Documents/Projects/erp/frappe-bench/apps/erp_mandi   tag -a v0.1.0 -m "First release" && git -C ~/Documents/Projects/erp/frappe-bench/apps/erp_mandi   push origin v0.1.0
git -C ~/Documents/Projects/erp/frappe-bench/apps/erp_control tag -a v0.1.0 -m "First release" && git -C ~/Documents/Projects/erp/frappe-bench/apps/erp_control push origin v0.1.0
```
State on 2026-11-29: erp_core **v0.1.0**, erp_mandi **v0.1.0**, erp_control **v0.1.1** (shop two-step off by default, ADR-056). From now on `bash deploy/release.sh` makes the next tags by itself (part J); the commands above are only for reference.
Before every commit the code is audited (secrets scan, tests). An audit on 2026-11-28 found and fixed: emails would have shown "Frappe" as sender name, and a user's own address could have been used as From (rejected by DMARC).
**Done when:** the tags show on GitHub (repo → Tags).

### A2. SSH key
**What:** reuse the key you already have. On the Mac: `ls ~/.ssh/*.pub` lists `id_ed25519.pub` (and `id_ed25519_hostinger.pub`, which belongs to Hostinger: leave it alone).
**Why:** Oracle servers allow no passwords. You log in with a key pair: the **public** half (`.pub`, like a lock) goes on every server; the **private** half (no `.pub`, the only key that opens it) stays on your Mac. One key can open any number of servers and accounts. Optional later: a separate key only for the ERP, `ssh-keygen -t ed25519 -f ~/.ssh/deskanion-erp` (then `ssh -i ~/.ssh/deskanion-erp ubuntu@IP`), so losing one key does not expose every server.
**Done when:** you know which file you use (`~/.ssh/id_ed25519.pub`). It is pasted into Oracle in part D.

### A3. Three GitHub tokens
**Why tokens:** a server cannot type your GitHub password, and GitHub stopped accepting passwords for git in 2021. A token is a limited password that can only do one job. Where git asks **"Password"**, you **paste the token**, never your GitHub password (typing the password gives *"Invalid username or token. Password authentication is not supported"*).

GitHub → your photo → **Settings → Developer settings → Personal access tokens**:

| Token | Type | Settings | Used |
|---|---|---|---|
| `deskanion-erp-read` | **Fine-grained tokens → Generate new token** | Resource owner **vkm-dev**; Expiration 1 year; Repository access **Only select repositories**: `erp_core`, `erp_mandi`, `erp_control`, `erp-platform`; Repository permissions **Contents: Read-only** (Metadata read-only is added by itself) | both servers (clone) + staging (`apps.json`). One token is enough for both: it can only read code |
| `deskanion-erp-packages-write` | **Tokens (classic) → Generate new token (classic)** | Expiration 1 year (Custom); tick **write:packages** only (it ticks read:packages by itself). Not `repo`, not `delete:packages` | staging only: uploads the built image |
| `deskanion-erp-packages-read` | **Tokens (classic)** | same expiration; tick **read:packages** only | production only: downloads the image |

Why two package tokens: if production were ever broken into, a read-only token means nobody could upload a fake image that your servers would later install. Why classic: GitHub's container registry accepts only classic tokens. Why an expiry: a token that never expires is dangerous if it leaks; put a calendar reminder a week before expiry (an expired token stops builds or downloads until you make a new one).
**Done when:** 3 tokens are in the password manager. If you lose one, open it on GitHub → **Regenerate token** (same settings, new value).

### A4. Backup key pair
**What (Mac):**
```bash
brew install age
age-keygen -o ~/Documents/Projects/erp/.private/backup-identity.txt
cat ~/Documents/Projects/erp/.private/backup-identity.txt
```
**Why:** every night the server packs all shop data and uploads it to Oracle Object Storage. Before uploading it **locks** (encrypts) the file, so even someone who got into the storage sees only scrambled data. `age-keygen` makes a padlock and its key: the **public key** (`age1…`, printed as `Public key: age1…`) can only lock; the **private key** (the file, line `AGE-SECRET-KEY-1…`) is the only thing that can open a backup. The `.private` folder is outside Git, so it is never uploaded.
**Most important:** lose the private key and **no backup can ever be opened again**. Keep it on the Mac **and** in the password manager. Production gets only the public key, so even a broken-into production server cannot open old backups.
**Done when:** the public key line and the whole file content are in the password manager.

---

## B. Oracle account (once)

1. **What:** sign up at oracle.com/cloud/free with the home region **India West (Mumbai)** (Hyderabad also works). **Why:** free servers can only be made in the home region, and it **cannot be changed later**. Ours: Mumbai, tenancy/root compartment **deskanion**.
2. **What:** ☰ → **Billing & Cost Management → Upgrade and Manage Payment → Upgrade to Pay As You Go**. **Why:** you still pay ₹0 inside the free limits, but Oracle stops reclaiming "idle" free servers (it can take back a free-only server whose CPU, network and memory stay under 20 % for 7 days, which would take the ERP offline), and "out of capacity" errors become rarer. A small refundable card check is made.
   **Check:** if the console shows a yellow banner *"Free Tier account. You are in a Free Trial…"*, the upgrade is not active yet. Open **Upgrade** in that banner: if it says Pay As You Go or "upgrade in progress", it is fine (the banner can lag a few hours); if it offers the upgrade, finish it before real shops go live.
3. **What:** ☰ → **Billing & Cost Management → Budgets → Create budget**: ₹500 a month, alerts at 50 % and 100 % to your email. **Why:** if anything ever starts costing money (a wrong size, extra backups), you get an email the same day.
4. **Why one account only for the ERP:** see "Accounts" in the picture above.
**Done when:** Billing shows Pay As You Go, the budget is listed, and the top bar shows **India West (Mumbai)**.

---

## C. Network (10 minutes, once)

**Why:** servers need a private network (VCN) with a door to the internet. Oracle blocks everything except SSH (port 22) by default; the ERP needs **HTTPS (port 443)** open too.

1. **What:** ☰ → **Networking → Virtual cloud networks → Actions → Start VCN Wizard → "Create VCN with Internet Connectivity"** → name `deskanion-erp-vcn`, keep the default address ranges → Create. **Why the wizard:** it builds the public and private subnets, internet gateway and routes in one go.
2. **Open the security list.** The wizard ends on the VCN page. If you left it: ☰ → **Networking → Virtual cloud networks** → `deskanion-erp-vcn`. (Nothing listed? Set **Compartment** on the left to **deskanion (root)**.) The VCN page has tabs: *Details · IP administration · Subnets · Gateways · Routing · Private service access · **Security** · VLANs · Work requests · Tags* (seen 2026-11-28):
   1. **Security** tab → under *Security lists* click **Default Security List for deskanion-erp-vcn**.
   2. **Security rules** tab → in the *Ingress rules* box click **Add Ingress Rules**.

   (Older consoles: a left menu *Security Lists* → the default list → *Ingress Rules*. Same result.)
3. Three rules are already there (port 22 from `0.0.0.0/0`, and 2 ICMP rules). **Keep all 3.** Fill the dialog exactly:

   | Field | Value |
   |---|---|
   | Stateless | **leave unticked** (a stateful rule lets replies go back out by itself) |
   | Source type | **CIDR** |
   | Source CIDR | `0.0.0.0/0` |
   | IP protocol | **TCP** |
   | Source port range | leave **empty** (= All) |
   | Destination port range | `443` |
   | Description | `HTTPS from Cloudflare (Caddy checks)` |

   Click **Add Ingress Rules**.
- Port 22 stays: servers accept only your SSH key, and fail2ban blocks password guessers. If your home/office IP is fixed, change its source to `YOUR.IP/32` for extra safety.
- **Never** open 3306 (database), 6379 (Redis), 8000 or 8080: they must never be reachable from the internet. Caddy on the server also refuses anything that does not come through Cloudflare.

**Done when:** the list shows **4 ingress rules**, including *TCP · 0.0.0.0/0 · destination port 443*.

---

## D. Create the two servers (15 minutes each)

**Why two:** every new version is tried on **staging** first, so a broken upgrade can never touch real shops on **production** (ADR-052).

### D1. Create the instance
☰ → **Compute → Instances → Create instance**. Do it once for staging, once for production (⚠️ marks the differences):

| Section | Staging | Production | Why |
|---|---|---|---|
| Name | `deskanion-erp-staging` | `deskanion-erp-production` ⚠️ | names appear in the prompt, so you always know which server you are on |
| Compartment | deskanion (root) | same | where everything else lives |
| Placement | default availability domain | same | Mumbai has one |
| Image | **Change image → Ubuntu → Canonical Ubuntu 24.04** → Select image | same | the scripts expect Ubuntu 24.04 (they refuse anything else) |
| Shape | **Change shape → Ampere → VM.Standard.A1.Flex**, **1 OCPU, 4 GB** | **1 OCPU, 8 GB** ⚠️ | ARM (Ampere) is the free shape; 4 + 8 = the free 12 GB. Check the "Always Free-eligible" label |
| Networking | VCN `deskanion-erp-vcn`, subnet **public subnet-deskanion-erp-vcn**, **Automatically assign public IPv4 address** on | same | the public subnet can be reached from the internet |
| Add SSH keys | **Paste public keys** (see below) | same | the only way to log in |
| Boot volume | tick **Specify a custom boot volume size**: **50 GB** | **100 GB** ⚠️ | 150 GB of the free 200 GB; production keeps shop data |
| Boot volume performance (VPU) | **10 VPU/GB (Balanced)**, the default: do not move the slider | same | Balanced is free and fast enough (about 3,000 disk operations a second at 50 GB; a bigger disk is also faster, so production's 100 GB gets about double). Higher performance (20+) costs money every month; "Lower cost" (0) makes the database slow. Can be changed later without rebuilding |

**SSH keys, in detail.** On the Create instance page (new consoles split it into steps on the left; the SSH box is near the bottom of **Networking**), the section **Add SSH keys** has four round buttons: *Generate a key pair for me · Upload public key files (.pub) · **Paste public keys** · No SSH keys*. Oracle pre-selects "Generate"; do not use it (it makes a new key you would have to download and manage).
1. On the Mac: `cat ~/.ssh/id_ed25519.pub | pbcopy` (copies the public key).
2. Click **Paste public keys** → click in the empty **SSH keys** box → **Cmd+V**.
3. Check: **one long line** starting `ssh-ed25519 AAAAC3Nz…` and ending with your Mac's name, no line breaks. Wrong or empty? Copy again, select all in the box, paste again.
("Upload public key files" also works, but macOS hides the `.ssh` folder: press **Cmd+Shift+.** in the file picker.)

Click **Create** and wait for **Running** (1–2 minutes).
**"Out of capacity for shape VM.Standard.A1.Flex":** common. Try another fault domain under Placement, or again in an hour or early morning. Pay As You Go usually gets through.

### D2. Test the login
**What (Mac):** copy **Public IP address** from the instance page, then `ssh ubuntu@PUBLIC_IP`, type `yes` the first time. **Why:** proves the key works before anything else is built on it.
**Done when:** the prompt is `ubuntu@deskanion-erp-staging:~$` (or `-production`). `exit` returns to the Mac.

### D3. Fixed (reserved) IP, on both servers
**Why:** the automatic IP can change when a server is stopped; Cloudflare would then send shops to the wrong place. A reserved IP never changes (2 are free).
1. ☰ → **Networking → IP management → Reserved public IPs → Reserve public IP address** → name `deskanion-erp-staging-ip` (or `-production-ip`) → **Reserve**.
2. The instance → **Networking** tab → click the VNIC under *Attached VNICs* → **IP administration** tab.
3. On the primary IP: **⋯ → Edit** → **No public IP** → **Update** (removes the temporary IP).
4. **⋯ → Edit** again → **Reserved public IP** → your reserved IP → **Update**.
5. The old IP stops working. Test again with `ssh ubuntu@NEW_IP` and write the IP down as **STAGING_IP** / **PRODUCTION_IP**.

### D4. Weekly whole-disk backup (production only)
**What it saves:** the **whole disk** of the server at that moment: Ubuntu, Docker, the secrets folder, and the shop databases and files (they are on the same disk). **Why:** a safety net if the whole server is lost (bad update, deleted by mistake). It is not the main backup: the nightly `erp.sh backup` (part K) saves each shop separately every night, copied off the server, and can put back **one** shop without touching the others.

| | Boot volume backup (Oracle, weekly) | `erp.sh backup` (nightly, part K) |
|---|---|---|
| What | the whole disk | each shop's database + files, separately |
| When | once a week | every night 02:30 IST + before every deploy |
| Restore | the whole server goes back to last week | one shop goes back to last night |

**Why not staging:** it holds only test shops; if it breaks, you rebuild it from this guide in about an hour and lose nothing real, and the free backup slots stay for production.
**Cost:** Oracle's free tier includes **5 volume backups**. *Weekly, keep 2 weeks* = one backup a week, each deleted at 2 weeks old, so about **2** exist at any time (briefly 3) → **₹0**. "Keep 2 weeks" does **not** mean 14 backups. Oracle cannot do "every alternate day" (only hourly, daily, weekly, monthly, yearly). *Daily, keep 4 days* (4 backups, briefly 5) is the most that stays free, but uses every free slot, so a manual backup would then cost money. Daily, keep 7 days costs money. Do not make manual backups and forget them: they count towards the 5.
1. Make the policy: ☰ → **Storage** → under *Block Storage* → **Backup Policies → Create backup policy** → name `deskanion-erp-weekly` → add one schedule: **Weekly, Full, retention 2 weeks** → **Create**.
2. Attach it: boot volumes are **not** in the Storage menu of the new console. Go ☰ → **Compute → Instances → deskanion-erp-production → Storage** tab → under *Boot volume* click **deskanion-erp-production (Boot Volume)** → **Backup policy** (Details tab, or ⋯ / Edit) → **deskanion-erp-weekly** → **Save**.
3. After the first week: ☰ → **Billing & Cost Management → Cost analysis** should still show ₹0.

**Done when:** both servers are Running, both have a reserved IP that works with `ssh`, and production's boot volume shows the policy **deskanion-erp-weekly**. Free totals check: 2 OCPU ✅, 12 GB ✅, 150 GB disk of 200 ✅.

---
