<!-- changed: 2026-12-15 · part: Backups and safety -->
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

1. **Once per copy name:** Cloudflare → DNS → add record `A`, name `stg-demo-copy`, the staging IP, Proxied. (Only needed to open it in a browser; same name every month.)
2. On **staging**:
   ```bash
   cd /opt/deskanion-erp/erp-platform
   bash deploy/server/erp.sh copy-from-production demo latest demo-copy
   ```
   `demo` = the production shop's short name (its address is `demo.deskanion.com`). `latest` = the newest of `daily/` and `midday/`. Another backup: `daily/20261201-023001-cron.tar.age`, `weekly/…`, `monthly/…` or `manual/…` (list them with the `rclone … lsf` command above, using `PRODUCTION_BACKUP_REMOTE`).
3. It ends with:
   ```
   PASS: stg-demo-copy.deskanion.com now holds a copy of demo.deskanion.com from backup 20261215-140002-midday.tar.age (emails muted, scheduler off).
     Open:   https://stg-demo-copy.deskanion.com
     Remove: bash deploy/server/erp.sh drop-copy demo-copy
   ```
4. Open the address, sign in with the **production** shop's user and password, and check: Khata book → the last bills are there (from just before the backup time); Reports → Balance due shows the same total as production; Shop menu opens. Emails are muted and the scheduler is off, so nothing reaches real customers.
5. Remove it: `bash deploy/server/erp.sh drop-copy demo-copy` (type the name to confirm). It refuses to delete a staging shop that is not a copy.

Write the date and the backup name in your notes. If anything failed, that is the most useful finding of the month: tell Claude Code what the screen said.

## 4. Practise on the Mac (20 minutes)

Same idea, on your laptop's dev setup, from a downloaded backup file. Needs the dev containers running (`bash deploy/dev.sh up`, chapter **Laptop: daily commands**) and `.private/backup-identity.txt`.

1. **Download one backup file.** Oracle Cloud → ☰ → Storage → Buckets → `deskanion-erp-backups-production` → Objects → open `daily/` (or `midday/`) → the newest file → ⋮ → **Download**. Or from Google Drive (backup account) → folder `deskanion-erp-backups-production/daily/`. It lands in `~/Downloads`, still locked.
2. On the Mac:
   ```bash
   cd ~/Documents/Projects/erp/erp-platform
   bash deploy/dev.sh practice-restore ~/Downloads/20261216-023001-cron.tar.age demo demo-practice
   ```
   `demo` = which shop in the file; `demo-practice` = the local copy's name. It unlocks the file, makes the empty shop `demo-practice.deskanion.localhost`, mutes emails and stops the scheduler **before** the data goes in, restores, updates it to the Mac's code version and switches two-step sign-in off (the Mac sends no email). The unlocked files are deleted straight away. About 5 minutes.
3. It ends with `PASS` and `Open: http://demo-practice.deskanion.localhost:18000`. Sign in with the production shop's users and passwords and look, as in 3.4.
4. Remove it: `bash deploy/dev.sh drop-practice demo-practice`. It refuses anything that is not a practice copy. Then delete the downloaded file from `~/Downloads` (and the Bin): it is real customer data.

Tested 2026-12-15 with a locked backup of the dev demo shop: the copy had the same 91 bills, 447 ledger rows and ₹37,488.14 due as the original, emails muted, scheduler off.

## 5. If something is wrong

| You see | It means | Do |
|---|---|---|
| healthchecks.io email "deskanion-erp backup is DOWN" | the 02:30 backup did not finish | `tail -50 /opt/deskanion-erp/state/cron.log`, then `erp.sh backup` by hand; it must end with `PASS` |
| `PROBLEM: second backup copy … failed` | the Google Drive copy failed (the Oracle copy is fine) | usually the Drive token: redo K3 steps 2–4 |
| `copy-from-production`: `No backup called …` | wrong name or folder | list with `rclone … lsf …/daily/` and copy the name exactly |
| `… is a staging shop, not a restored copy` | the copy name is a real staging shop | pick another copy name, e.g. `demo-copy` |
| `practice-restore`: `No shop 'x' in this backup` | the short name is wrong | the message lists the shops in that file |
| Signing in fails on a copy | wrong user (staging/Mac users are not the same as production) | use the production shop's own sign-in |
