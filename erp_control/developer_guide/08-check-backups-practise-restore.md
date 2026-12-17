<!-- changed: 2026-12-17 · part: Backups and safety -->
# Check backups and practise a restore

**Why:** a backup that has never been opened is only a hope. This chapter answers three questions, with the exact commands and what you should see:

1. Did last night's backup really run? (2 minutes, any day)
2. Can I open a production backup without touching production? (staging, 15 minutes, once a month)
3. Can I open one on my Mac? (20 minutes, when you want to see a shop's data offline, or if staging is down)

## 1. What runs by itself, and how long it is kept

| When (IST) | What | Folder in the bucket | Kept | Also on Google Drive (chapter K3) |
|---|---|---|---|---|
| Every night 02:30 | every shop + admin panel, checked, locked, uploaded | `daily/` | 15 days | yes, 14 days |
| Every Sunday night | the same file again | `weekly/` | 70 days | no |
| 1st of the month | the same file again | `monthly/` | 400 days | no |
| Every day 14:00 | the same, midday | `midday/` | 7 days | yes, 14 days |
| Before every deploy | `erp.sh deploy` takes one first | `predeploy/` | 60 days | yes |
| Before every restore | safety copy of what is replaced | `prerestore/` | 60 days | no |
| When you type `erp.sh backup` | a manual one | `manual/` | until you delete it | yes |

Only production runs the 02:30 and 14:00 backups (crontab made by `erp.sh install-cron`). Every file is locked with the backup **public** key; only the **private** key (`backup-identity.txt`, keep-safe kit row 1) opens it. Each backup is checked right after it is made: the database dump is read to the end and the files and config must be there.

**Example:** on Tuesday 16 Dec at 09:00 the newest copies are `daily/20261216-023001-cron.tar.age` and `midday/20261215-140002-midday.tar.age`. If the server died now, you would lose at most the bills typed since 02:30.

## 2. Did the backup run? (2 minutes)

You normally do nothing: healthchecks.io emails you if a backup did not run by 04:30, or if the hourly check fails. To look yourself, on **production** (`ssh` as in chapter G):

```bash
cd /opt/deskanion-erp/erp-platform
bash deploy/server/erp.sh check
```
You should see `PASS` at the end. A line like `PROBLEM: newest backup is 31 hours old` means the nightly backup did not run: look at the log (next command) and run `erp.sh backup` by hand.

```bash
tail -30 /opt/deskanion-erp/state/cron.log
```
Each night ends with `off-server copy: oci:deskanion-erp-backups-production/daily/20261216-023001-cron.tar.age (encrypted)`, then (if the Drive copy is set up) `second copy: gdrive:…` and `PASS`.

```bash
rclone --config /opt/deskanion-erp/secrets/rclone.conf lsf oci:deskanion-erp-backups-production/daily/
```
One file per night, newest last. The same with `midday/`, `weekly/`, `monthly/`. Size of each: add `--format "ps"`. A shop's backup grows with its bills; a sudden drop to a much smaller size is worth a look.

## 3. Practise on staging (once a month, 15 minutes)

This makes a **practice copy** of one production shop on staging from a real backup, lets you sign in and look, then throws it away. Production is never touched.

**Why you do not see it in the admin panel:** the copy is made by the server command, not by the panel, on purpose: it is not a client, it must never be billed, emailed or sent changes. It exists only between steps 2 and 5.

1. **Once, permanent:** Cloudflare → DNS → record `A`, name `stg-restore-test`, the staging IP, Proxied. Always use the copy name `restore-test`, so this one record serves every practice. **Why:** a name without its own record falls under `*.deskanion.com`, which points to production, and the page says "stg-…deskanion.com does not exist" (seen 2026-12-17 with a one-off copy name).
2. On **staging**:
   ```bash
   cd /opt/deskanion-erp/erp-platform
   bash deploy/server/erp.sh copy-from-production demo latest restore-test
   ```
   `demo` = the production shop's short name (its address is `demo.deskanion.com`). `latest` = the newest of `daily/` and `midday/`. Another backup: `daily/20261201-023001-cron.tar.age`, `weekly/…`, `monthly/…` or `manual/…` (list them with the `rclone … lsf` command above, using `PRODUCTION_BACKUP_REMOTE`).
3. It ends with:
   ```
   PASS: stg-restore-test.deskanion.com now holds a copy of demo.deskanion.com from backup 20261215-140002-midday.tar.age (emails muted, scheduler off).
     Open:   https://stg-restore-test.deskanion.com
     Remove: bash deploy/server/erp.sh drop-copy restore-test
   ```
4. Open the address, sign in with the **production** shop's user and password, and check: Khata book → the last bills are there (from just before the backup time); Reports → Balance due shows the same total as production; Shop menu opens. Emails are muted and the scheduler is off, so nothing reaches real customers.
5. Remove it: `bash deploy/server/erp.sh drop-copy restore-test` (type the name to confirm). It refuses to delete a staging shop that is not a copy.

Write the date and the backup name in your notes. If anything failed, that is the most useful finding of the month: tell Claude Code what the screen said.

## 4. Practise on the Mac (20 minutes)

Same idea, on your laptop's dev setup, from a downloaded backup file. Needs the dev containers running (`bash deploy/dev.sh up`, chapter **Laptop: daily commands**) and `.private/backup-identity.txt`.

1. **Download one backup file.** Oracle Cloud → ☰ → Storage → Buckets → `deskanion-erp-backups-production` → Objects → open `daily/` (or `midday/`) → the newest file → ⋮ → **Download**. Or from Google Drive (backup account) → folder `deskanion-erp-backups-production/daily/`. It lands in `~/Downloads`, still locked.
2. On the Mac:
   ```bash
   cd ~/Documents/Projects/erp/erp-platform
   bash deploy/dev.sh practice-restore ~/Downloads/20261216-023001-cron.tar.age demo demo-practice
   ```
   `demo` = which shop in the file; `demo-practice` = the local copy's name. It unlocks the file, makes the empty shop `demo-practice.deskanion.localhost`, mutes emails and stops the scheduler **before** the data goes in, restores, puts back the shop's own switches (Khata, cash sale, tax %, ...) and encryption key from the backup's `site_config_backup.json` (without them every screen says "not switched on for this shop"; all steps with reasons: section 6), updates it to the Mac's code version and switches two-step sign-in off (the Mac sends no email). The unlocked files are deleted straight away. About 5 minutes.
3. It ends with `PASS` and `Open: http://demo-practice.deskanion.localhost:18000`. Sign in with the production shop's users and passwords and look, as in 3.4.
4. Remove it: `bash deploy/dev.sh drop-practice demo-practice`. It refuses anything that is not a practice copy. Then delete the downloaded file from `~/Downloads` (and the Bin): it is real customer data.

Tested 2026-12-17 with a real production backup (data and switches as on production). Tested 2026-12-15 with a locked backup of the dev demo shop: the copy had the same 91 bills, 447 ledger rows and ₹37,488.14 due as the original, emails muted, scheduler off.

## 5. If something is wrong

| You see | It means | Do |
|---|---|---|
| healthchecks.io email "deskanion-erp backup is DOWN" | the 02:30 backup did not finish | `tail -50 /opt/deskanion-erp/state/cron.log`, then `erp.sh backup` by hand; it must end with `PASS` |
| `PROBLEM: second backup copy … failed` | the Google Drive copy failed (the Oracle copy is fine) | usually the Drive token: redo K3 steps 2–4 |
| `copy-from-production`: `No backup called …` | wrong name or folder | list with `rclone … lsf …/daily/` and copy the name exactly |
| `… is a staging shop, not a restored copy` | the copy name is a real staging shop | pick another copy name, e.g. `restore-test` |
| `practice-restore`: `No shop 'x' in this backup` | the short name is wrong | the message lists the shops in that file |
| Signing in fails on a copy | wrong user (staging/Mac users are not the same as production) | use the production shop's own sign-in |

## 6. What happens inside, step by step (what and why)

**A. The backup (production, by itself at 02:30 and 14:00)**

| # | What | Why |
|---|---|---|
| 1 | Every shop and the admin panel are saved, each in its own folder inside **one** file | one file per night is simple to keep, copy and check |
| 2 | Per shop 3–4 files: `…-database.sql.gz` (bills, customers, payments, ledger), `…-files.tar` and `…-private-files.tar` (uploads such as the bill logo), `…-site_config_backup.json` (the shop's **switches**: Khata, cash sale, mandi tax %, plan, and its **encryption key**) | a shop is its database **and** its settings file; the data alone does not work |
| 3 | The dump is read to the end and the files must be there | a broken backup is found the same night, not in an emergency |
| 4 | The file is locked with the **public** key (`backup-recipient.txt`) → `….tar.age` | someone who gets the file cannot read customer data |
| 5 | Uploaded to the Oracle bucket (`daily/`, `midday/`, …) and the Google Drive copy if set up | a lost server does not take its backups with it |

**B. The practice restore on the Mac (`dev.sh practice-restore FILE SHOP COPY`)**

| # | What it does | Why |
|---|---|---|
| 1 | Checks the file and `.private/backup-identity.txt` exist; refuses a name that is a real dev shop | never overwrite real work |
| 2 | Unlocks the file with the **private** key into a folder only you can read | only the private key opens it |
| 3 | Finds the shop's folder (the other shops are ignored) | one file holds all shops |
| 4 | Makes an empty shop `COPY.deskanion.localhost` | a place for the data |
| 5 | Sets `mute_emails`, `pause_scheduler`, `erp_restored_copy` **before** data goes in | no email or reminder can reach a real customer; only `drop-practice` may delete it |
| 6 | Restores the database and the uploaded files | the data |
| 7 | Puts back the shop's switches and encryption key from `site_config_backup.json` (not the link to the admin panel) | without it every screen says "not switched on for this shop" (found 2026-12-17); without the key saved passwords cannot be read |
| 8 | `migrate` to the Mac's code, local address, two-step sign-in off | the copy matches the code on the Mac; the Mac sends no code email |
| 9 | Deletes the unlocked files | real customer data never stays loose on the Mac |
| 10 | You check: New bill and Khata book open, newest bill just before the backup time, Balance due as on production | proves the backup really brings a shop back |
| 11 | `dev.sh drop-practice COPY`, then delete the downloaded file and empty the Bin | it is real customer data |

**C. The practice restore on staging (`erp.sh copy-from-production SHOP latest restore-test`)**

| # | What it does | Why |
|---|---|---|
| 1 | Refuses unless it runs on **staging**; takes a lock | a copy must never be made on production; two runs at once could mix files |
| 2 | Refuses if `stg-restore-test` is a real staging shop (not marked as a copy) | never overwrite a staging shop made in the panel |
| 3 | Needs `PRODUCTION_BACKUP_REMOTE` and the private key in staging `secrets/` | staging may **read** production's bucket; only staging holds the private key, production never |
| 4 | `latest` = the newest file in `daily/` and `midday/` (names start with date and time); checks the file exists | you get the freshest backup without typing its name |
| 5 | Downloads it from the Oracle bucket into a private folder | the backup comes from where it really lives, as after a real loss |
| 6 | Unlocks it and finds the shop's folder (`SHOP.deskanion.com`) | one file holds all shops |
| 7 | Makes the empty shop `stg-restore-test.deskanion.com` (first time only) | a place for the data |
| 8 | `mute_emails`, `pause_scheduler`, `erp_restored_copy` **before** the data | the backup carries production's unsent emails and the email password; nothing may reach customers |
| 9 | Maintenance mode on | nobody signs in half-way |
| 10 | Restores database + files, then the shop's switches and encryption key, **never** the admin-panel link (`erp_control_tenant`) | the same restore a lost server would get; the panel must never treat a copy as a client |
| 11 | `migrate`, address `https://stg-restore-test.deskanion.com`, scheduler off, maintenance off, deletes the unlocked files, writes a log line | copy matches staging's code; no real data left loose |
| 12 | You check in the browser; then `erp.sh drop-copy restore-test` (you type the name) | proves the backup; real customer data is not kept |

**What to compare:** the Shop menu box **Khata money due** adds only customers who **owe**; customers with advance money are not subtracted. A total of all ledger balances (owed minus advance) is therefore a little lower: compare the box with the same box on production, not with such a total.

Example (2026-12-17): the first production shop from that night's `daily/` file → bills, payments, customers and Khata money due all as on production, newest bill from just before 02:30, 20 switches back. Same on staging from the 14:00 backup.

## 7. If you lose `backup-identity.txt` (the backup private key)

The private key is kept in **four** places (chapter K2, row 1): the Mac `.private/`, the staging server `/opt/deskanion-erp/secrets/`, the password manager (secure note), and inside the locked keep-safe kit file on Google Drive. Losing the Mac copy is therefore **not** a problem; losing all four is.

**Only the Mac copy lost** (new Mac, deleted file, disk failure): put it back from any other copy, then check it.
1. From the password manager: make `~/Documents/Projects/erp/.private/backup-identity.txt` and paste the whole note (the comment lines and the `AGE-SECRET-KEY-1…` line). Or from staging: `scp ubuntu@STAGING_IP:/opt/deskanion-erp/secrets/backup-identity.txt ~/Documents/Projects/erp/.private/` (if it says permission denied, copy it on staging with `sudo` first). Or from the kit: download `deskanion-kit-DATE.tar.age`, `age -d deskanion-kit-DATE.tar.age | tar -xf -` (asks the kit passphrase).
2. `chmod 600 ~/Documents/Projects/erp/.private/backup-identity.txt`
3. Check that it is the right key: `age-keygen -y ~/Documents/Projects/erp/.private/backup-identity.txt` prints a line `age1…`; it must be **the same** as `cat /opt/deskanion-erp/secrets/backup-recipient.txt` on production. Then a practice restore (section 4) proves it.

**All copies lost:** every backup made so far can **never** be opened again, by anyone (not by Oracle, not by us). The shops themselves are fine as long as production runs. Act the same day:
1. Make a new key pair on the Mac: `age-keygen -o ~/Documents/Projects/erp/.private/backup-identity.txt` (it prints the new public key `age1…`).
2. Production: put the new public key in `/opt/deskanion-erp/secrets/backup-recipient.txt` (one line). Staging: put the new private key file in `/opt/deskanion-erp/secrets/backup-identity.txt` (`chmod 600`) and the public key in its `backup-recipient.txt`.
3. On production: `bash deploy/server/erp.sh backup` → `PASS`. This is the first backup you can open again. Prove it with a practice restore (section 4).
4. Save the new private key in the password manager and run `bash deploy/make-kit.sh` again; upload the new kit to Google Drive and delete the old kit.
5. Old backups cannot be opened and expire by themselves (daily 15 days … monthly about a year). Until new weekly and monthly copies exist, you cannot go back further than the new key's first backup.

**Prevention:** after any key change, and once a quarter, check that all four copies are there and that the `age1…` line matches production (step 3 above).
