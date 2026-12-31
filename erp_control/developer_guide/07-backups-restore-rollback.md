<!-- changed: 2026-12-31 · part: Backups and safety -->
# K. Backups, restore, rollback, keep-safe kit, Google Drive copy

## K. Backups, restore and rollback

**Off-server copies:** on each server create `/opt/deskanion-erp/secrets/rclone.conf` (mode 600). Use the Access key, Secret key and namespace from part F:
```ini
[oci]
type = s3
provider = Other
access_key_id = ACCESS_KEY_FROM_F4
secret_access_key = SECRET_KEY_FROM_F4
endpoint = https://NAMESPACE.compat.objectstorage.ap-mumbai-1.oraclecloud.com
region = ap-mumbai-1
force_path_style = true
no_check_bucket = true
```
Our endpoint: `https://bmqwqnnk1xin.compat.objectstorage.ap-mumbai-1.oraclecloud.com`.

- Production: `server.env` gets `BACKUP_REMOTE=oci:deskanion-erp-backups-production`. Put only the **public** key (`age1…`, part A4) in `/opt/deskanion-erp/secrets/backup-recipient.txt`.
- Staging: `BACKUP_REMOTE=oci:deskanion-erp-backups-staging`, `PRODUCTION_BACKUP_REMOTE=oci:deskanion-erp-backups-production`, and both `backup-recipient.txt` (public key) and `backup-identity.txt` (private key, mode 600). Staging needs the private key to rehearse with production copies.
- Test: `bash deploy/server/erp.sh backup`. It must print `off-server copy: …` and `PASS`.

| Situation | Command (on that server) |
|---|---|
| Backup now | `erp.sh backup` |
| New version broke something, no real work done since | `erp.sh rollback` (code goes back to the last release marked good; data stays) |
| New version damaged data | `erp.sh rollback --restore-data` (every shop goes back to the backup taken just before the deploy; asks you to type RESTORE; takes a safety copy first) |
| One shop needs yesterday's data | `erp.sh restore sharma-jaipur /opt/deskanion-erp/backups/FOLDER/sharma-jaipur.deskanion.com` (asks you to type the shop name; takes a safety copy first) |
| Admin panel needs yesterday's data | `erp.sh restore admin /opt/deskanion-erp/backups/FOLDER/admin.deskanion.com` (part P5 says what to re-check afterwards) |
| Server lost completely | New server (parts D, G), `erp.sh deploy SAME_TAG`, download the newest `.tar.age` from the bucket, `age -d -i backup-identity.txt FILE \| tar -xf -`. Then **admin site first**: `erp.sh restore admin FOLDER/admin.deskanion.com --new`, then each shop: `erp.sh restore SLUG FOLDER/SLUG.deskanion.com --new` (`--new` makes the empty site and fills it from the backup). Then on each shop's panel page **Check health** and **Send changes**. Or restore the weekly boot volume backup (D4) and then the newest nightly shop backups |

**Monthly restore drill (10 minutes):** opens a real production backup **on staging**, proves the data is inside, then throws the copy away. Production is never touched. A backup that has never been restored is only a hope.
1. Cloudflare DNS (once, permanent; always use the copy name `restore-test`): `A` record `stg-restore-test` → staging IP, Proxied. Only needed to open it in a browser.
2. On **staging**:
   ```bash
   bash deploy/server/erp.sh copy-from-production demo latest restore-test
   ```
   `latest` = the newest of the 02:30 (`daily/`) and 14:00 (`midday/`) backups (since 2026-12-15; a 14:00 one by name: `midday/NAME.tar.age`). At the end it prints the address to open and the delete command. Step-by-step with examples, and the same practice on the Mac: chapter **Check backups and practise a restore**. Before the first night, use a manual one: list with `rclone --config /opt/deskanion-erp/secrets/rclone.conf lsf oci:deskanion-erp-backups-production/manual/`, then `… copy-from-production demo manual/NAME.tar.age restore-test`. The copy gets emails muted and the scheduler off, so it never mails real customers. It refuses to overwrite a staging shop that is not a copy (D-36).
3. Open `https://stg-restore-test.deskanion.com`, sign in (same users and passwords as the production shop), check the last bills are there.
4. `bash deploy/server/erp.sh drop-copy restore-test` (type the name to confirm).

**Example:** a bill for Mahesh Sabji Bhandar made in `demo` this afternoon, a backup this evening, the copy on staging shows that bill: the backup works.

Note: `manual/` backups have no delete rule in the bucket; remove old ones by hand now and then (Oracle → bucket → Objects → `manual/`).

## K2. The keep-safe kit, and getting a lost server back in about an hour

**Why:** the bucket holds the data, but it is locked with keys that live on the servers. If a server is lost, you need those keys from somewhere else. Keep one copy in your password manager and one encrypted file off the Mac (e.g. Google Drive). Never in Git, never in chat.

| # | What | Where it is now | Why you need it after a crash |
|---|---|---|---|
| 1 | **Backup private key** `backup-identity.txt` (`AGE-SECRET-KEY-1…`) | Mac `.private/`, staging `secrets/` | **The** most important file: without it no backup can ever be opened |
| 2 | Production `secrets/` folder: `server.env` (DB_PASSWORD, ADMIN_PASSWORD, SMTP, healthcheck URLs), `rclone.conf`, `backup-recipient.txt`, `origin.pem`, `origin.key` | `/opt/deskanion-erp/secrets/` on production | Put it back as is, and the new server is configured |
| 3 | Staging `secrets/` folder (same files + `apps.json`, `backup-identity.txt`) | same path on staging | Same, for staging |
| 4 | SSH private key `~/.ssh/id_ed25519` | Mac | Log in to the servers |
| 5 | GitHub tokens (read, packages-write, packages-read) + their expiry dates | password manager | Clone the code, download/upload the image. Can be remade on GitHub |
| 6 | Brevo SMTP key, Oracle Access/Secret key, Cloudflare Origin certificate | inside #2 already | Can be remade in each website if lost (new key → update `server.env` / `rclone.conf` / `origin.*`) |
| 7 | Logins: Oracle, Cloudflare, GitHub, Brevo, healthchecks.io, Gmail (with their two-step backup codes) | password manager | Everything else is reached through these |
| 7b | Website (deskanion.com): code in GitHub `vkm-dev/deskanion-website`; Brevo API key `deskanion-website` only in Cloudflare (deskanion-site → Settings); enquiries in Cloudflare KV `deskanion-leads` | GitHub and Cloudflare, not on the servers | A lost server does not touch it. Lost Mac: clone the repo and deploy (Q2). Lost key: make a new Brevo API key, paste it into `BREVO_API_KEY`, deploy (Q4) |
| 8 | The release name running on production (`erp.sh check` first line, e.g. `2026.11.29-2`) | `check` | Deploy the same version on the new server |

**Make the kit (on the Mac, after any change to a secrets folder), one command:**
```bash
cd ~/Documents/Projects/erp/erp-platform && bash deploy/make-kit.sh
```
It asks the production IP once (remembered in `~/deskanion-kit/servers.conf`), downloads both `secrets` folders, adds the backup private key, asks you to **make up a passphrase** (save it in the password manager as "Deskanion kit passphrase"), locks everything into `~/deskanion-kit/deskanion-kit-DATE.tar.age`, deletes the unlocked copies by itself and tests the locked file (passphrase once more). Ends with `PASS: …`. Upload that one file to Google Drive. Also keep the content of `~/Documents/Projects/erp/.private/backup-identity.txt` as a secure note in the password manager.

Open it later: `age -d deskanion-kit-DATE.tar.age | tar -xf -` (asks the passphrase).

**A lost production server, back in about an hour (least effort):**
1. Oracle: create a new instance exactly as in part D (same shape, your SSH key). Move the **reserved IP** to it (D3), so Cloudflare needs no change.
2. On it: `git clone` erp-platform to `/opt/deskanion-erp/erp-platform` (G1), `sudo bash deploy/server/server-setup.sh` (G2).
3. Put the kit back: `scp production-secrets.tar` to the server, `sudo tar -C /opt/deskanion-erp -xf production-secrets.tar`, then `sudo chmod 700 /opt/deskanion-erp/secrets`. Skip `erp.sh init` (it would make new passwords).
4. `docker login ghcr.io` (G5), then `bash deploy/server/erp.sh deploy SAME_RELEASE`.
5. Data: download the newest backup from the bucket (compare the newest file in `daily/` and in `midday/`, take the later one), open it on the Mac or staging (needs the private key), copy the folder to the server, then `erp.sh restore admin FOLDER/admin.deskanion.com --new` and for each shop `erp.sh restore SLUG FOLDER/SLUG.deskanion.com --new` (part K table).
6. `install-cron`, `mail`, `check` → PASS. In the panel, each shop → **Check health**.

Faster still, if the disk itself is fine but the server is broken: restore the **weekly boot volume backup** (D4) as a new instance, then restore only the newest nightly shop backups on top.

Lost **only** data, not the server: `erp.sh restore` (part K table). Lost only a key: make a new one on that website and update the file in `secrets/`.

---

## K3. Second copy on Google Drive (free; built 2026-12-03, set up 2026-12-29)

**Why:** every backup copy is at Oracle (server, bucket and boot volume backups). If the Oracle account is ever locked or closed, all of them go together. A second copy at Google removes that one weak point. The files are the same `.tar.age` files, locked with our backup key, so Google can never read shop data.

**What gets copied:** the 02:30 and 14:00 backups, the backup before each deploy and manual backups (not pre-restore safety copies), into `daily/`, `midday/`, `predeploy/` and `manual/`. Copies older than `BACKUP_REMOTE_2_KEEP_DAYS` (we use **30**, user decision 2026-12-17; default 14) are deleted for good (not left in Drive's bin, which also uses space). If the Drive copy fails, the backup and the Oracle copy still finish; `erp.sh check` (hourly) then says `PROBLEM: second backup copy … failed` and healthchecks.io emails you.

**Cost:** ₹0 within Google's free 15 GB (shared with that account's Gmail and Photos). A new shop's backup is about 1–2 MB; a busy shop after a year may be a few tens of MB (estimate: measure with `ls -lh` on the server). Measured 2026-12-17: one backup of all shops is about 6 MB; 2 a day × 30 days ≈ 0.4 GB. Example later: 30 shops × 20 MB × 2 a day × 30 days ≈ 36 GB, so watch it: `rclone about gdrive:` on production. When it gets near 15 GB: lower `BACKUP_REMOTE_2_KEEP_DAYS`, or buy Google One 100 GB (and change the privacy page and Rules page, which say 30 days).

**Set up (production, 20 minutes, once):**
1. Make a **separate Google account** only for backups (e.g. `deskanion.backups@gmail.com`), with two-step sign-in. Save it in the password manager. **Why:** not your personal mail; if it is ever hacked, only locked files are there.
2. **Own Google client** (rclone's shared one stops working during 2026): in Google Cloud, as the backup account, make project `deskanion-backups` → **Google Auth Platform → Branding**: app name, support email, home page and privacy link `https://admin.deskanion.com/privacy` (public through the Cloudflare Access public path override, with `/assets/*` and `/website_script.js`), authorized domain `deskanion.com`, no logo → **Audience → Publish app** (must say **In production**: a Testing app's sign-in stops after 7 days) → **APIs & Services → Library → Google Drive API → Enable** → **Clients → Create client → Desktop app** `rclone`. Keep its ID and secret out of Git and chat.
3. On the Mac: `brew install rclone`, then `rclone config` → `n` (new) → name `gdrive` → storage `drive` → paste your client_id and client_secret → scope **`drive.file`** (rclone sees only the files it made, nothing else in that Drive) → root folder and service account empty → advanced config `n` → auto config `y` → a browser opens: sign in with the **backup account** → "Google hasn't verified this app": Advanced → Go to the app → Continue → shared drive `n` → `y` to keep.
4. `rclone mkdir gdrive:deskanion-erp-backups-production` and `rclone lsd gdrive:` (shows the folder).
5. Copy the whole `[gdrive]` section from `~/.config/rclone/rclone.conf` (it holds the token: never in Git or chat) and add it below `[oci]` in `/opt/deskanion-erp/secrets/rclone.conf` on production (keep mode 600). Then delete it from the Mac: `rclone config delete gdrive`.
6. In production `server.env` add `BACKUP_REMOTE_2=gdrive:deskanion-erp-backups-production` and `BACKUP_REMOTE_2_KEEP_DAYS=30`.
7. Test: `bash deploy/server/erp.sh backup` → it must print `second copy: gdrive:…/manual/…` and `PASS`. Tomorrow check the first nightly copy: `rclone --config /opt/deskanion-erp/secrets/rclone.conf lsf gdrive:deskanion-erp-backups-production/daily/` (one file per night).
8. Add the backup Google account to the keep-safe kit list (K2, row 7) and run `deploy/make-kit.sh` again (rclone.conf changed).

**Restore from Drive** (only if Oracle is lost): download the newest `daily/….tar.age` (rclone with the same config, or the Drive website signed in as the backup account), then follow part K "Server lost completely" from `age -d`.

---
