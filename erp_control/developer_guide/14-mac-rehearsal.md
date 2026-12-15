<!-- changed: 2026-12-15 · part: Laptop and demos -->
# Mac rehearsal: admin panel and a release on the laptop

## Mac rehearsal: admin panel + release (T-070 step 7c)

You run this on the Mac, step by step, before the first Oracle deployment. It builds the real server image and runs the real `erp.sh` on a throwaway **staging-pattern** stack. It is separate from the dev stack (`deskanion-erp-dev`), which keeps running untouched.

Time: about 2–3 hours, mostly waiting for two image builds. Everything here is synthetic.

**Three places, always marked:**
- **[Mac]** = a normal Mac Terminal.
- **[tool]** = inside the Linux "tool" container (step 3). `erp.sh` needs Linux tools, so it runs there.
- **[browser]** = Chrome on the Mac.

**Write down each result** in the table at the end (PASS / FAIL + what you saw). If a step fails, stop, copy the full output, and bring it to Claude Code. Do not fix scripts by hand.

---

## 0. Before you start (10 minutes)

1. **[Mac]** Docker Desktop → Settings → Resources: Memory **at least 8 GB**, then Apply & restart.
2. **[Mac]** Free disk space. The build cache from the last rehearsal is safe to clear (cache only, no data):
   ```bash
   docker builder prune -f
   df -h /System/Volumes/Data      # want at least 25 GB free
   ```
3. **[Mac]** Have ready: a GitHub **fine-grained read token** ("deskanion-erp-read", guide part A3) with read access to `erp_core`, `erp_mandi` and `erp_control`.

## 1. Put the code on GitHub with rehearsal tags (15 minutes)

The build downloads the apps by **tag** from GitHub, exactly as on the server. Commit your work first (your normal way), then:

**[Mac]**
```bash
cd ~/Documents/Projects/erp/frappe-bench/apps
git -C erp_control push -u origin main          # first push of erp_control (after its first commit)
git -C erp_core    push && git -C erp_core    tag v0.2.0-rc.1 && git -C erp_core    push origin v0.2.0-rc.1
git -C erp_mandi   push && git -C erp_mandi   tag v0.2.0-rc.1 && git -C erp_mandi   push origin v0.2.0-rc.1
git -C erp_control tag v0.1.0-rc.1 && git -C erp_control push origin v0.1.0-rc.1
for a in erp_core erp_mandi erp_control; do git -C $a ls-remote --tags origin | tail -1; done   # each shows its tag
```
(`-rc.1` tags are rehearsal tags; the real release later uses `v0.2.0` / `v0.1.0`. If a tag already exists, use `-rc.2`.)

`erp-platform` does **not** need to be committed for this: the tool container uses your folder as it is.

## 2. The rehearsal folder (5 minutes)

**[Mac]**
```bash
R=$HOME/deskanion-erp-rehearsal          # plays the role of /opt/deskanion-erp
mkdir -p "$R"
git init -q "$R/frappe_docker"
git -C "$R/frappe_docker" remote add origin https://github.com/frappe/frappe_docker.git
git -C "$R/frappe_docker" fetch -q --depth 1 origin 2b26e9ab8d751e5ea33bb7b930aea3550bb81ded
git -C "$R/frappe_docker" checkout -q --detach FETCH_HEAD
git -C "$R/frappe_docker" rev-parse HEAD     # must print 2b26e9ab8d751e5ea33bb7b930aea3550bb81ded (FRAPPE_DOCKER_COMMIT in deploy/versions.env)
```
It must be under your home folder (Docker Desktop shares `/Users`). Paths inside and outside the tool container are **the same**, so Docker can find the files.

## 3. The tool container (5 minutes, once)

**[Mac]**
```bash
R=$HOME/deskanion-erp-rehearsal
P=$HOME/Documents/Projects/erp/erp-platform
docker run -it --name deskanion-erp-tool --network host \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -v "$R:$R" -v "$P:$P:ro" -e ERP_HOME="$R" -e R="$R" -w "$P" \
  ubuntu:24.04 bash
```
**[tool]** (you are now inside; the prompt starts with `root@`)
```bash
export DEBIAN_FRONTEND=noninteractive
apt-get update -q && apt-get install -y -q docker.io docker-compose-v2 docker-buildx git curl openssl python3 jq age rclone nano ca-certificates
docker ps --format '{{.Names}}' | head -3      # must list your Mac's containers (e.g. deskanion-erp-dev-frappe-1)
docker compose version && docker buildx version
```

- If you close this window: **[Mac]** `docker start -ai deskanion-erp-tool` brings you back (tools stay installed).
- `--network host` lets `erp.sh` health checks reach the stack on `127.0.0.1:18443`.

## 4. Server settings (10 minutes)

**[tool]**
```bash
bash deploy/server/erp.sh init staging         # makes $R/secrets/server.env; says what is still needed
printf 'HTTPS_PUBLISH_PORT=18443\n' >> "$R/secrets/server.env"
sed -i 's#^CUSTOM_IMAGE=.*#CUSTOM_IMAGE=local/deskanion-erp#' "$R/secrets/server.env"   # never pushed anywhere
grep -E '^(ERP_ENV|ERP_DOMAIN|CUSTOM_IMAGE|HTTPS_PUBLISH_PORT)=' "$R/secrets/server.env"
```
Expect `ERP_ENV=staging`, `ERP_DOMAIN=deskanion.com`, `CUSTOM_IMAGE=local/deskanion-erp`, `HTTPS_PUBLISH_PORT=18443`.

A test certificate instead of Cloudflare's (30 days, this Mac only):
```bash
openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj "/CN=deskanion.com" \
  -addext "subjectAltName=DNS:*.deskanion.com,DNS:deskanion.com" \
  -keyout "$R/secrets/origin.key" -out "$R/secrets/origin.pem"
chmod 600 "$R/secrets/origin."*
```
The build recipe (the token is typed, not shown):
```bash
cp deploy/server/apps.json.example "$R/secrets/apps.json" && chmod 600 "$R/secrets/apps.json"
read -rsp "GitHub read token: " T; echo
sed -i -e "s/GITHUB_READ_TOKEN/$T/" -e "s/ERP_CORE_TAG/v0.2.0-rc.1/" -e "s/ERP_MANDI_TAG/v0.2.0-rc.1/" \
  -e "s/ERP_CONTROL_TAG/v0.1.0-rc.1/" "$R/secrets/apps.json"; unset T
grep -c x-access-token "$R/secrets/apps.json"   # 3 (the 3 app lines) ; never cat this file in chat
bash deploy/server/erp.sh init staging            # must end with: PASS
```

## 5. Build and first deploy (40–60 minutes)

**[tool]**
```bash
bash deploy/server/erp.sh build 2026.11.27-1 --no-push     # 20-40 min; ends with PASS
```
**Done when:** `PASS: built local/deskanion-erp:2026.11.27-1` and the app list shows `erp_core`, `erp_mandi` **and `erp_control`** with the rc tags.
```bash
bash deploy/server/erp.sh deploy 2026.11.27-1              # ends with PASS (no shops yet)
bash deploy/server/erp.sh admin-site                       # ends with "OK https://stg-admin.deskanion.com"
bash deploy/server/erp.sh bench stg-admin.deskanion.com list-apps   # only frappe and erp_control (no shop apps)
```
If `admin-site` says "not answering yet", run **[tool]** `curl -sk https://127.0.0.1:18443/api/method/ping -H 'Host: stg-admin.deskanion.com'` and note the output.

## 6. Open the panel in the browser (5 minutes)

**[Mac]** Point the test addresses to this Mac (you remove them in step 13):
```bash
sudo sh -c 'echo "127.0.0.1 stg-admin.deskanion.com stg-demo.deskanion.com stg-demo-b.deskanion.com stg-demo2.deskanion.com" >> /etc/hosts'
grep '^ADMIN_PASSWORD=' ~/deskanion-erp-rehearsal/secrets/server.env      # the panel's Administrator password (synthetic)
```
**[browser]** `https://stg-admin.deskanion.com:18443` → certificate warning (expected: test certificate). Chrome: click on the page and type `thisisunsafe`. Sign in as **Administrator** with that password → **Apps → Shops**.
- If you see **"Forbidden"**: note it (Caddy did not see the Mac as a local address) and bring it to Claude Code.
- Every link the panel shows (e.g. **Open shop**) has no `:18443`. Add it by hand in this rehearsal.

## 7. Make two shops from the panel (20–30 minutes)

**[browser]**
1. **Shops → Settings** (Control Settings): **Shop domain** shows `deskanion.com`. Leave sign-up off.
2. **Shops → Plans → New**: Plan name `Starter`, Product `Mandi` → Save.
3. **Shops → Clients → New**: Shop name `Demo Mandi`, Address name `demo`, Plan `Starter`, Short code `DM`, Sells `Vegetables and fruits`, **untick Two-step sign-in for Owner** (no email in this rehearsal) → Save → **Create shop** → confirm. Wait for the progress line to finish (5–10 min). Done when the page says the shop was created and **Last problem** is empty.
4. Same for `Demo B Mandi`, address `demo-b`, short code `DB`, Sells **`Fruits only`**. Later, its Owner's **Shop settings → What you sell** shows Fruits on and Vegetables off.
5. On `demo`: **Sign-in details → Show**: 5 logins appear. **Administrator → Show password**: a password appears (different from `ADMIN_PASSWORD`).
6. **[browser]** private window: `https://stg-demo.deskanion.com:18443/desk/shop-today` → sign in with the **Owner** login → the shop screen opens.
7. Same private window: sign out, sign in as **Administrator** with the shop's own password → works. Sign out, try `ADMIN_PASSWORD` → **refused**.
8. Ready-made items: still signed in on `demo` as Owner (sign in again if needed) → **Shop settings → What you sell**: Vegetables and Fruits both on, with their items listed. Then private window on `https://stg-demo-b.deskanion.com:18443/desk/shop-settings` → Owner of `demo-b` → **Fruits on, Vegetables off**. The Counter on `demo-b` offers only fruits.

**[tool]**
```bash
bash deploy/server/erp.sh check               # PASS: 3 sites "OK" (stg-admin, stg-demo, stg-demo-b)
bash deploy/server/erp.sh check-isolation     # every line PASS (shops cannot see each other)
```

## 8. Panel actions on a shop (15 minutes)

**[browser]** on `demo-b` in the panel:
1. **Record payment** (any synthetic amount, today) → Paid until moves forward; History shows it.
2. **Pause shop** → confirm. **[browser]** private window: Owner sign-in on `stg-demo-b…:18443` → refused with the plain "paused" message. Administrator (shop's own password) can still sign in.
3. **Resume shop** → Owner can sign in again.
4. **Check health** → users, last sign-in, bills, database size appear. **Back up now** → done.

## 9. Back up, then restore the admin site (15 minutes)

**[tool]**
```bash
bash deploy/server/erp.sh backup               # PASS; WARNING about BACKUP_REMOTE is expected here
ls "$R/backups"                                # newest folder name, e.g. 20261127-153000-manual
F="$R/backups/<NEWEST FOLDER>"                 # put the real name in
ls "$F"                                        # 3 folders: stg-admin…, stg-demo…, stg-demo-b…
```
**[browser]** In the panel, after the backup: **Record payment** on `demo` (a second, small one). Note the new Paid until.

**[tool]**
```bash
bash deploy/server/erp.sh restore admin "$F/stg-admin.deskanion.com"    # type: admin  → PASS
```
**[browser]** Reload the panel and sign in again if asked. **Done when:** the payment made after the backup is **gone** (that is the expected result; guide part P5), and the two shops are still listed. Press **Send changes** on `demo` → done.

## 10. Rebuild a "lost" shop from its backup (10 minutes)

This plays "server lost": the backup of `demo` is put into a site that does not exist yet (`demo2`).

**[tool]**
```bash
bash deploy/server/erp.sh restore demo2 "$F/stg-demo.deskanion.com"          # must REFUSE: says add --new
bash deploy/server/erp.sh restore demo2 "$F/stg-demo.deskanion.com" --new    # type: demo2 → PASS
bash deploy/server/erp.sh bench stg-demo2.deskanion.com show-config | grep -E 'erp_|encryption'
```
**Done when:** the config lists `erp_control_tenant` (= `demo`), `erp_tenant`, the `erp_mandi_…_policy` switches and `encryption_key`. **[browser]** `https://stg-demo2.deskanion.com:18443` → sign in with `demo`'s Owner login → the same data as `demo`.

(`stg-demo2` exists only in this rehearsal; it is removed with everything in step 13.)

## 11. The guards (5 minutes)

**[tool]**
```bash
bash deploy/server/erp.sh new-shop x-test "X Test" XT < /dev/null     # STOP: needs a person at the keyboard
bash deploy/server/erp.sh new-shop x-test "X Test" XT                 # shows the EMERGENCY ONLY warning; type: no
                                                                       # → "Not confirmed; nothing changed."
bash deploy/server/erp.sh check | grep -c x-test                       # 0 (no shop was made)
bash deploy/server/erp.sh two-step admin on
bash deploy/server/erp.sh bench stg-admin.deskanion.com execute frappe.db.get_single_value --args '["System Settings","enable_two_factor_auth"]'   # 1
bash deploy/server/erp.sh two-step admin off                           # do this before signing out: there is no email here for the code
bash deploy/server/erp.sh bench stg-admin.deskanion.com execute frappe.db.get_single_value --args '["System Settings","enable_two_factor_auth"]'   # 0
```

## 12. A second release, then roll back (40–60 minutes)

**[tool]**
```bash
bash deploy/server/erp.sh build 2026.11.27-2 --no-push     # faster now (cache); PASS
bash deploy/server/erp.sh deploy 2026.11.27-2              # backup of all sites incl. admin → migrate → PASS
```
**[browser]** Panel opens; `demo` opens; **Check health** on `demo` works (the worker on the new release can reach shops).
```bash
bash deploy/server/erp.sh rollback                         # PASS: back on 2026.11.27-1
bash deploy/server/erp.sh check                            # every site answers
```
**[browser]** Panel and `demo` still open, data unchanged.

## 13. Clean up (10 minutes). REHEARSAL ONLY: never on a server

These delete the rehearsal stack and its synthetic data. They do **not** touch the dev stack (`deskanion-erp-dev…`).

**[tool]**
```bash
bash deploy/server/erp.sh stop
exit
```
**[Mac]**
```bash
docker ps -a --filter label=com.docker.compose.project=deskanion-erp --format '{{.Names}}'   # check: only deskanion-erp-… rehearsal containers
docker rm -f $(docker ps -aq --filter label=com.docker.compose.project=deskanion-erp)
docker volume ls --format '{{.Name}}' | grep '^deskanion-erp_'      # check: deskanion-erp_sites, deskanion-erp_db-data, … (NOT deskanion-erp-dev_…)
docker volume rm $(docker volume ls -q | grep '^deskanion-erp_')
docker rmi local/deskanion-erp:2026.11.27-1 local/deskanion-erp:2026.11.27-2
docker rm deskanion-erp-tool
rm -rf ~/deskanion-erp-rehearsal                                     # synthetic passwords and backups
sudo sed -i '' '/deskanion\.com/d' /etc/hosts
docker ps --format '{{.Names}}' | grep deskanion-erp-dev         # dev stack still running
```
The rc tags on GitHub can stay.

## What this rehearsal cannot test

Real Oracle servers, GHCR push/pull, Cloudflare (Access, Turnstile, origin certificate, real IPs), outgoing email (sign-up codes, reminders, two-step codes), off-server backup copies. These are checked on the real staging server (guide parts H and P).

## Results (fill in, then give this table to Claude Code)

| Step | What | PASS / FAIL + note |
|---|---|---|
| 4 | `init staging` ends with PASS | |
| 5 | build -1 (erp_control in app list) | |
| 5 | deploy -1 | |
| 5 | admin-site OK; `list-apps` = frappe + erp_control only | |
| 6 | panel opens in browser (no "Forbidden") | |
| 7 | demo + demo-b created from the panel | |
| 7 | owner sign-in; shop Administrator password works; `ADMIN_PASSWORD` refused | |
| 7 | What you sell: demo both on; demo-b Fruits only | |
| 7 | `check` and `check-isolation` | |
| 8 | payment, pause blocks Owner, resume, health, backup now | |
| 9 | backup (3 sites); restore admin; later payment gone; Send changes | |
| 10 | restore without `--new` refused; with `--new` PASS; `erp_*` keys back; Owner sign-in on demo2 | |
| 11 | new-shop refuses without keyboard and on wrong word; two-step admin on/off | |
| 12 | build -2, deploy -2, panel works; rollback to -1 | |
| 13 | cleanup done, dev stack still running | |
