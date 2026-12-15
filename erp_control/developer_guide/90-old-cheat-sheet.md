<!-- changed: 2026-12-15 · part: Old notes (kept for reference) -->
# Old: laptop cheat sheet (11 Nov 2026)

> Kept as written on 11 Nov 2026. **Out of date in places:** the shops t018, t055 and test-newshop and their t027-… logins were deleted on 30 Nov; shops are now made in the admin panel (`dev.sh new-shop` is only an emergency fallback). For today's commands use chapter **Laptop: daily commands**.

## Deskanion ERP Cheat Sheet: From Setup to Client Demo

Last checked: 2026-11-11 on this Mac. Keep this file open during setup and demos.

| Part | What it covers |
|---|---|
| **A** | Words you must know |
| **B** | Before-demo checklist (tick each box) |
| **C** | Commands |
| **D** | Logins |
| **E** | Screens explained |
| **F** | Demo script (word by word) |
| **G** | Demo data |
| **H** | Problems and fixes |
| **I** | How it is built |
| **J** | Safety rules |
| **K** | Brand-new machine |
| **L** | Running tests |
| **M** | After a change: restart Docker? Check in browser |
| **N** | **Set up a new shop (step by step)** |
| **O** | Project status |

---

## A. Words you must know

### Mandi (business) words
| Word | Meaning | Example |
|---|---|---|
| **Mandi** | Wholesale fruit and vegetable market | A shop that buys from farmers and sells to hotels, shops and walk-ins |
| **Khata** | Credit account: the customer takes goods now and pays later | Gupta Hotel buys ₹3,180 today and pays next week |
| **Credit limit** | The most a khata customer may owe | Sharma: ₹20,000. The Counter blocks a bill above this unless the Owner gives a reason. |
| **Balance due** | What a customer still owes | Bill ₹4,520 − paid ₹3,000 = ₹1,520 due |
| **Part payment** | Paying only some of what is due | Sharma paid ₹3,000 of ₹4,520 |
| **Walk-in customer** | A one-time buyer who pays on the spot (Cash/UPI) | Walk-in Customer |
| **Inward / goods arrival** | Goods coming into the shop from a farmer or trader | 20 crates of tomato from Ramesh Patel |
| **Gross weight** | Produce + crates/bags together on the scale | 540 Kg |
| **Tare weight** | Weight of the empty crates/bags | 20 crates × 2 Kg = 40 Kg |
| **Net weight** | Gross − tare = the real produce | 540 − 40 = 500 Kg |
| **Declared weight** | What the farmer *says* he sent | 510 Kg declared, but 10 Kg was spoiled |
| **Shortfall** | Declared − accepted, with a written reason | "10 Kg spoiled tomatoes rejected" |
| **Today's rate** | Selling price per Kg for today, set each morning | Tomato ₹26/Kg |
| **Wastage** | Stock thrown away (rotten) | Recorded as "Stock out: Wastage" |
| **Statement** | A customer's khata history (bills, payments, balance) | Shared by link; the customer opens it with the last 4 digits of their phone |

### ERPNext / system words
| Word | Meaning |
|---|---|
| **Site** | One shop's own ERP with its own database. Each client = one site. |
| **Default site** | The site the browser opens on this laptop. Change it with `dev use`. |
| **Document** | Any record: a bill, payment, item, customer… |
| **Draft** | Saved but **not final**. Can still be changed. Doesn't change stock or money. |
| **Submit** | Makes a document **final**: stock and money change. It can't be edited after this. |
| **Cancel** | The only way to undo a submitted document. It stays in history (nothing is deleted). |
| **Sales Invoice** | ERPNext's name for a **Bill** |
| **Payment Entry** | ERPNext's name for a **Payment** |
| **Stock Entry** | ERPNext's name for **Stock in / out** |
| **Item** | A product (Tomato) |
| **Warehouse** | Where stock is kept. Here: *Stores*. |
| **Role** | What a user is allowed to do (Cashier, Owner…) |
| **Desk** | The ERPNext screen after login |
| **Administrator** | The super user. For setup only. **Never show it to clients.** |
| **Docker / container** | The "box" that runs ERPNext on your Mac. Docker Desktop must be open. |

---

## B. Before-demo checklist (tick each box)

**The day before**
- [ ] Docker Desktop is installed and opens.
- [ ] `dev up` → all 4 containers "Up/healthy" (`dev status`).
- [ ] `dev start`, then the browser shows the login page (`dev open`).
- [ ] The Owner user logs in, sees the **Mandi** tile, and it opens **Shop today**.
- [ ] Demo data is present (Items show Tomato, Onion…). If not, run `dev seed-demo`.
- [ ] Practise section F once, end to end.
- [ ] `dev backup` (a safe copy before the demo).

**30 minutes before**
- [ ] Laptop charged, notifications off, browser zoom 110–125% (Cmd +).
- [ ] Docker Desktop open → `dev up` → `dev start` (or check it's already running: `dev open`).
- [ ] Log in as **Owner** in a normal window and as **Cashier** in an Incognito window.
- [ ] Open these tabs: **Counter**, **Bills**, **Balance due list**, **Stock on hand**.
- [ ] Close the Administrator session.

**After the demo**
- [ ] Write down the client's answers (section F, last step).
- [ ] `Ctrl+C` in the server terminal → `dev stop`.

---

## C. Commands

Run once, so you can type `dev` from any folder:
```sh
echo "alias dev='bash ~/Documents/Projects/erp/erp-platform/deploy/dev.sh'" >> ~/.zshrc && source ~/.zshrc
```

| Command | What it does | When |
|---|---|---|
| `dev up` | Starts the 4 containers (data kept) | Every time, first |
| `dev start` | Starts the ERP server. **Keep the terminal open.** | Every time, second |
| `dev open` | Opens the default site in the browser | Every time, third |
| `dev stop` | Stops everything (data kept) | When finished |
| `dev status` | Shows whether the containers are running | When unsure |
| `dev use <site>` | Changes which shop opens (then restart the server) | Switching shops |
| `dev seed-demo` | Fills the vegetable shop with demo data (safe to repeat) | Before a demo |
| `dev seed-demo t055-x20261104.localhost` | Fills the fruit shop | Optional |
| `dev new-shop sharma-mandi.localhost "Sharma Mandi" SM 6` | **Makes a complete new client shop in one go (about 7 minutes):** site, ERPNext, company with Indian accounts, all Mandi screens and features, 6% mandi tax, 5 staff users with passwords. Add `veg` or `fruit` at the end for demo data. Safe to repeat. Part N. | New client |
| `dev two-step <site> on` / `off` | Two-step login (phone authenticator app) for Administrator and Owner. **Off on laptop shops** (no email to send the QR). **Turn it on before a shop is used over the internet**, after setting up an email account in the shop. | Before going online |
| `dev mandi-enable <site>` | Switches on all Mandi features for a shop and creates its basics (Cash/UPI, Walk-in customer, 5 users). Safe to repeat. | New client shop |
| `dev backup` | Safe copy into `~/Documents/Projects/erp/backups/` | Before demos and changes |
| `dev test <site> [app]` | Runs automatic checks | Developers |
| `dev shell` | Terminal inside the container (`exit` to leave) | Advanced |

To restart the server: `Ctrl+C` in its terminal, then `dev start`.
If it's running in the background: `dev stop`, `dev up`, `dev start`.

---

## D. Logins

| User | Login ID | Use |
|---|---|---|
| **Owner** | `t027-mandiowner@example.invalid` | **Main demo user**: sees everything in the shop |
| **Cashier** | `t027-mandicashier@example.invalid` | Shows a simple Counter-only job |
| Stock Keeper | `t027-mandistockkeeper@example.invalid` | Records goods arrivals |
| Accountant | `t027-mandiaccountant@example.invalid` | Payments and reports |
| Rate Manager | `t027-mandiratemanager@example.invalid` | Sets today's rates |
| Administrator | `Administrator` | **Setup only** |

Fruit shop (t055) users: `owner@t055-x20261104.example.invalid`, `cashier@…`, `stockkeeper@…`, `accountant@…`, `ratemanager@…` (same pattern). Set passwords with the command below, using `--site t055-x20261104.localhost` and these emails.

**Passwords**
- **Administrator:** `grep ADMIN_PASSWORD ~/Documents/Projects/erp/.private/runtime.env`
- **Set or change the Administrator password of a shop** (replace `NEW_PASSWORD`; one line per shop):
  ```sh
  docker exec -w /workspace/frappe-bench deskanion-erp-dev-frappe-1 bench --site t018-20261020a.localhost set-admin-password 'NEW_PASSWORD'
  docker exec -w /workspace/frappe-bench deskanion-erp-dev-frappe-1 bench --site t055-x20261104.localhost set-admin-password 'NEW_PASSWORD'
  docker exec -w /workspace/frappe-bench deskanion-erp-dev-frappe-1 bench --site test-newshop.localhost set-admin-password 'NEW_PASSWORD'
  ```
  For any other shop, change the `--site` name. Log in as `Administrator` with that password.
- **test-newshop (and every shop made with `dev new-shop`):** staff logins and passwords are in `~/Documents/Projects/erp/.private/logins-<shop>.txt`.
- **Demo users:** set your own once (replace `YOUR_PASSWORD`):
  ```sh
  for r in owner cashier stockkeeper accountant ratemanager; do docker exec -w /workspace/frappe-bench deskanion-erp-dev-frappe-1 bench --site t018-20261020a.localhost set-password t027-mandi$r@example.invalid 'YOUR_PASSWORD'; done
  ```
- Never put passwords in Git or docs.

**Adding a user for a real client** (as Administrator):
1. **User → + Add User**, then fill in email and name, then Save.
2. In **Roles**, tick **one** `Mandi …` role, then Save.
3. Never tick System Manager or Administrator.

---

## E. Screens explained (what the client sees)

After login, Mandi users see one **Mandi** tile, which opens **Shop today**: big buttons (**New bill**, **Take payment**, **Goods arrival**, **Today's rates**, **Khata customers**) and today's numbers (sold today, khata sold, mandi tax collected, khata money due, stock left, goods arrivals waiting for the Owner). Each person sees only the buttons and numbers for their job. The left sidebar has everything else.

| Screen | ERPNext name | What the shopkeeper does | Who uses it |
|---|---|---|---|
| **Shop today** | Shop today page | Home screen: today's sales, mandi tax, who owes money, stock left, arrivals to approve. **Take payment** records khata money (Cash/UPI) without opening any ERPNext form. | Everyone (each sees their part) |
| **Wastage / stock count** | Wastage and stock count page | **Spoiled stock**: type how many Kg went bad + reason. **Stock count**: type what you weighed in the store; only the difference is posted. Both wait for the Owner, who presses **Approve** or **Reject** (with a reason). | Stock Keeper, Owner |
| **Give back advance** | Shop today button | A customer paid more than they owed (advance). Owner picks the customer (only those with an advance are listed), amount, Cash/UPI, reason. Never more than the advance. | Owner |
| **Return goods** | Return goods page | Owner finds the bill (search customer or bill number), types how much came back: **good** (goes back to stock) or **spoiled** (credit only), writes a reason, saves. Cash bill: give money back by Cash/UPI. Khata bill: taken off what they owe. Mandi tax on the returned goods is given back too. | Owner |
| **Counter** | Mandi Counter page | Fast billing. Pick a customer, add items and Kg, then choose **Cash / UPI / Khata**. Save, then Print. It shows stock left and what the customer owes. | Cashier, Owner |
| **Bills** | Sales Invoice | List of all bills. Open, print, or make a return. | Owner, Accountant |
| **Payments** | Payment Entry | Money received against khata. Older bills are cleared first. | Accountant, Owner |
| **Goods arrival** | Goods arrival page | Simple screen: supplier, item, crates, weight with crates, empty crates weight; it shows the real (net) weight. Saved arrivals wait on **Shop today** until the Owner presses **Approve**. | Stock Keeper, Owner |
| **Stock in / out** | Stock Entry | (Full ERPNext form, not needed in the demo.) Goods arrival (gross, tare, net, shortfall), wastage, count difference. The Stock Keeper **saves**; only the Owner **submits** (approves), and then stock goes up. | Stock Keeper, Owner |
| **Customers** | Customer | Name, phone, khata credit limit | Owner |
| **Items** | Item | Produce list, Kg, crate/bag | Owner |
| **Today's rates** | Today's rates page | One list of all items with the price now. Type a new price only where it changed, press **Save new rates**. The Counter uses it straight away. | Rate Manager, Owner |
| **Today's rate (full form)** | Daily Item Rate | The day's price per Kg; the Counter uses it automatically | Rate Manager, Owner |
| **Shared statements** | Statement Share Link | Creates a link a customer can open to see their khata | Owner, Accountant |
| **Daily sales** report | Mandi Daily Sales | Today's totals: cash, UPI, khata | Owner |
| **Balance due list** report | Mandi Balance Due | Who owes how much | Owner, Accountant |
| **Stock on hand** report | Mandi Stock on Hand | Kg left of each item | Owner, Stock Keeper |

**Status colours on documents:** *Draft* (grey) = not final · *Submitted / Paid / Unpaid* = final · *Cancelled* (red) = reversed and kept in history.

---

## F. Demo script (about 7 minutes, word by word)

Log in as **Owner** on the vegetable shop (t018).

| # | Click | Say |
|---|---|---|
| 1 | Login → **Mandi** tile → **Shop today** | "This is your shop on one screen: what you sold today, mandi tax collected, who owes you money, stock left, and goods deliveries waiting for your OK. Your staff see only what they need." |
| 2 | **Today's rate** | "Every morning you set the price per Kg once. The cashier can't change it, so no mistakes and no cheating." |
| 3a | **Goods arrival** button → supplier → Tomato, 20 crates, 540 Kg with crates, 40 Kg empty crates → the screen shows **500 Kg** → slip 510 → reason "10 Kg spoiled" → price/Kg → **Save** | "Type what the scale shows; the system does the maths. It now waits for you." |
| 3b | **Shop today** → **Waiting for Owner** → **Check and approve** → **Approve: add to stock** | "Goods came (truck, loader or tempo): 20 crates, 540 Kg on the scale, crates weigh 40, so 500 Kg net. The farmer said 510, and the 10 Kg spoiled is written as the reason. The Stock Keeper saves it; you, the Owner, approve it, and only then does stock go up." |
| 4 | **Counter** → Walk-in → Tomato 5 Kg, Onion 2 Kg → **Cash** → Save → Print | "A bill in 10 seconds. The price comes from today's rate. Stock goes down by itself." |
| 5 | **Counter** → Sharma Sabzi Bhandar → items → **Khata** → Save | "For regular buyers on credit. See: it shows how much they owe and how much more they can buy." |
| 6 | **Payments** → open Sharma's ₹3,000 | "When they pay part, the oldest bill is cleared first." |
| 7 | **Balance due list** | "Every evening: who owes you money." |
| 8 | **Shared statements** | "Send the customer a link on WhatsApp. They open it with the last 4 digits of their phone." |
| 9 | **Daily sales**, **Stock on hand** | "Close of day: total sales and stock left." |
| 10 | Ask questions | Re-weighing and deductions? Crate weight fixed or weighed? Internet goes down, what then? Printer type? WhatsApp needed? How many staff, and what does each do? |

**Tips**
- If something fails during the demo, say "this is a test copy" and move to the next screen.
- Don't open the Administrator login in front of the client.
- Use the laptop only. A phone can't reach this test server.

---

## G. Demo data

| | **Vegetable shop: `t018-20261020a.localhost`** (demo) | **Fruit shop: `t055-x20261104.localhost`** |
|---|---|---|
| Scenario | Daily trading | Fruit wholesaler with a big supermarket buyer |
| Items | Tomato ₹26, Onion ₹30, Potato ₹22, Cauliflower ₹32, Green Chilli ₹60, Carrot ₹36 (per Kg) | Apple, Banana, Mango, Grapes, Pomegranate |
| Customers | Sharma Sabzi Bhandar (limit ₹20k), Gupta Hotel (₹15k), Annapurna Restaurant (₹10k) | Fresh Juice Corner, City Supermart, Shree Fruit Cart (no khata) |
| Bills | 4 Cash/UPI + 3 Khata | 2 Cash/UPI + 2 Khata (City Supermart ₹23,550) |
| Payments | Sharma ₹3,000 cash, Gupta ₹2,000 UPI | Fresh Juice Corner paid in full (₹2,900 UPI), City Supermart ₹10,000 cash |
| Still owed | Sharma ₹1,520 · Gupta ₹1,180 · Annapurna ₹2,060 | City Supermart ₹13,550 · Shree Fruit Cart can't buy on khata (no limit) |
| Goods arrivals | 2 approved (tomato shortfall 10 Kg) | Apple approved; grapes and pomegranate waiting for Owner approval (grapes shortfall 5 Kg) |
| Fill it with | `dev seed-demo` | `dev seed-demo t055-x20261104.localhost` |

Old development test data was removed on 2026-11-11; only the demo items, customers and suppliers above are left.

**Product rules (decided 2026-11-10):**
- **Mandi tax** (market fee) is added to every cash and khata bill as its own line, e.g. `Goods total ₹410 · Mandi tax (6%) ₹24.60 · Bill total ₹434.60`. Each shop sets its own rate: `bash deploy/dev.sh mandi-enable SITE 6` (use `0` for none). Both demo shops use 6%. Returns give back the fee on the returned goods. The fee is booked to the **Mandi Fee Payable** account (money owed to the mandi committee).
- Goods arrivals: the Stock Keeper saves them, and only the **Owner approves**.
- Only the **Owner** can reduce a bill afterwards (Bills → Bill return), and must give a reason.
- Both shops have every Mandi feature. A new client shop: `dev new-shop …` (part N).
- **Not yet:** offline mode (after demos), and phone access to this laptop setup.

---

## H. Problems and fixes

| You see | Why | Fix |
|---|---|---|
| `AttributeError: is_ajax` on every page | The default site has no database | `dev use t018-20261020a.localhost`, then restart the server |
| "Please setup default outgoing Email Account" at login | Two-factor login is on, and email isn't set up | `docker exec -w /workspace/frappe-bench deskanion-erp-dev-frappe-1 bench --site t018-20261020a.localhost execute frappe.db.set_single_value --args '["System Settings","enable_two_factor_auth",0]'` |
| ERPNext tile and "No permission for Page" | Old screen cached | Reload with Cmd+Shift+R, or log out and in. Direct link: `http://t018-20261020a.localhost:18000/desk/shop-today` |
| Both shop addresses show the same data | The server always shows the default site | `dev use <site>`, then restart the server |
| Page doesn't load | The server isn't running | `dev start` |
| `Address already in use` | A server is already running | Just use `dev open` |
| `Cannot connect to the Docker daemon` | Docker Desktop is closed | Open it, wait, then `dev up` |
| Wrong password | — | Section D |
| `Private runtime env must exist with mode 0600` | File permission | `chmod 600 ~/Documents/Projects/erp/.private/runtime.env` |
| Counter: "no credit limit: khata sale not allowed" | Customer has no khata limit | Use Cash/UPI, or set a limit in **Customers** |
| Counter: not enough stock | Item sold out | Pick another item, or run `dev seed-demo` on a fresh site |
| Rate missing on the Counter | No rate set for today | Set it in **Today's rate**, or run `dev seed-demo` (adds today's rates) |
| `dev backup` says "would prune older loose backups" | Safety stop | Ask before cleaning up old backups |
| Anything else | — | Read the end of `~/Documents/Projects/erp/frappe-bench/logs/frappe.log` |

**Demo data is a day old?** Rates are per day. Run `dev seed-demo` on the demo morning to add today's rates (bills already made are not repeated).

---

## I. How it is built

```
Browser ─► localhost:18000 ─► Frappe container ─► MariaDB database (Docker volume)
```

| Folder in `~/Documents/Projects/erp/` | What |
|---|---|
| `SETUP-AND-TEST-ERP.MD` | This sheet |
| `erp-platform/` | Main Git repo: docs, roadmap, `deploy/dev.sh`, `deploy/seed-demo-data.py` |
| `frappe-bench/apps/` | Code: `frappe`, `erpnext` (never edit) + `erp_core`, `erp_mandi` (ours) |
| `frappe-bench/sites/` | One folder per shop: t018 (demo), t055 (fruit/test) |
| `frappe-bench/logs/` | Error logs |
| `backups/` | Backups and the archive of old test files |
| `.private/` | Passwords: never share or commit |

The database lives in a Docker volume (`deskanion-erp-dev_mariadb-data`), **not** in a folder.

---

## J. Safety rules

1. **Never** run `docker compose down -v` or delete Docker volumes. That deletes every database.
2. Run `dev backup` before demos and big changes.
3. Passwords stay in `.private/`.
4. Demo on t018; experiment and test on t055.
5. Clients get `Mandi …` roles only.
6. Mistakes in bills: **Cancel**, then make a new one. Never delete.

---

## K. Brand-new machine (not this Mac)

```sh
cd ~/Documents/Projects/erp/erp-platform
dev init          # private passwords (outside Git)
dev validate
dev up
dev bootstrap     # install Frappe + ERPNext into an empty bench
dev provision --site t011-ID.localhost
dev mandi-setup --site SITE.localhost
dev use SITE.localhost
dev start
```

Then do steps D (passwords) and H (two-factor) as needed. Full detail: `erp-platform/docs/DOCKER_SETUP.md` §10.

---

## L. Running tests

Run tests on the fruit/test site (t055), never the demo site.
```sh
dev test t055-x20261104.localhost                 # all Mandi checks
dev test t055-x20261104.localhost erp_mandi --module erp_mandi.tests.test_cash_sale
```
`OK` = passed, `FAILED` = something broke.

### Security checks (T-030)

| Command | Checks |
|---|---|
| `bash deploy/dev.sh test t018-20261020a.localhost erp_mandi --module erp_mandi.tests.test_security` | Each staff role sees and does only its job (Cashier no buying cost, no cancel; Stock Keeper no money; no one deletes bills; only Owner approves; every Mandi server call needs permission). Works on any shop. |
| `bash deploy/dev.sh check-isolation` | Shops stay separate on real addresses: a login from one shop is a stranger on every other shop; no customer leaks. |

### Error and history checks (T-031)

| Command | Checks |
|---|---|
| `bash deploy/dev.sh test t055-x20261104.localhost erp_mandi --module erp_mandi.tests.test_opening` | Opening khata: Owner only, reason needed, owes or paid ahead, corrections post only the difference, no future date, a payment settles it, an advance can be given back, no hand-made opening bills. |
| `bash deploy/dev.sh test t055-x20261104.localhost erp_mandi --module erp_mandi.tests.test_audit` | Screens never show Python errors (plain words, or a short code to give the developer); every money or stock action is in "Who did what" once, with who, when and reason; only the Owner can read it; nobody can change or delete it. |

**If a screen says "Something went wrong ... code: ABC123":** nothing was saved. Try once more. If it happens again, give the code to the developer. Developer: Desk → Error Log, search the code (it can take a minute to appear).

## M. After every change: does Docker need a restart? How to check it in the browser

**Docker / server**

| What changed | What to do |
|---|---|
| Python code (`.py`) in `erp_mandi` / `erp_core` | Nothing. The folder is shared with Docker and the dev server reloads itself in about 2 seconds. |
| Screen code (`.js`, `.html` in a page or print format) | Mandi screens (pages) are cached by the server: run `bench --site SITE clear-cache` in `dev shell`, then **Cmd+Shift+R**. Claude does this for you after a screen change. |
| New page, new field, new permission, `fixtures/` or `hooks.py` | Run `bash deploy/dev.sh shell`, then `bench --site t018-20261020a.localhost migrate` (and the same for `t055-x20261104.localhost`). Then Cmd+Shift+R. |
| A site setting (`mandi-enable`, mandi tax %) | Nothing. The command clears the cache itself. |
| Docker itself was stopped (laptop restarted) | `bash deploy/dev.sh up`, then `bash deploy/dev.sh start` |
| Screen still shows the old version | `bench --site SITE clear-cache`, then Cmd+Shift+R. Still old: Ctrl+C the server and `bash deploy/dev.sh start` again. |

Claude runs the migrate step for you after each task and says so in its report.

**Checking a task in the browser (about 5 minutes)**

1. Open `http://t018-20261020a.localhost:18000/desk/shop-today` and press **Cmd+Shift+R**.
2. Log in as the **Owner** and click through what the task changed (the report names it).
3. Open a **private window**, log in as the **Cashier** or **Stock Keeper**, and check they see only their own buttons.
4. Do one real action end to end (one bill, one payment, one goods arrival) and check the number on **Shop today** changes.
5. If something looks wrong, take a screenshot and paste it into the chat.

Test data you make in the browser stays on the demo shop. Before a client demo, take a backup first with `bash deploy/dev.sh backup` (run with `SITE=t018-20261020a.localhost`) so you can go back to it.

## N. Set up a new shop (step by step)

Use this every time you set up a shop for a new trader. About 15 minutes plus their data.

### N1. Before you start (2 minutes)

- [ ] Docker Desktop is running.
- [ ] `dev up` done (containers running; check with `dev status`).
- [ ] `dev backup` done (a safe copy before you change anything).
- [ ] Ready from the trader: shop/company name, a short code (2-6 capital letters), their mandi tax % (6 for now), names of their staff and roles, their item list (with unit), customers (with credit limit), and suppliers.

### N2. Make the shop (one command, about 7 minutes)

Run from the `erp-platform` folder (or use `dev` instead of `bash deploy/dev.sh`):

```
bash deploy/dev.sh new-shop sharma-mandi.localhost "Sharma Mandi" SM 6
```

| Part | Meaning | Rule |
|---|---|---|
| `sharma-mandi.localhost` | The shop's address | small letters, digits, dashes, ending `.localhost` |
| `"Sharma Mandi"` | Company name on bills | in quotes |
| `SM` | Short code (shows in account names, e.g. "Stores - SM") | 2-6 capital letters, cannot be changed later |
| `6` | Mandi tax % (buyer pays, shown on the bill) | change later with `dev mandi-enable SITE 7` |
| `veg` or `fruit` (optional) | Fill with demo data | **leave out for a real client** |

What it does, in order (each step is skipped if already done, so it is safe to run again if it stops halfway):

1. Creates the site and installs ERPNext + our two apps.
2. Creates the company: Indian chart of accounts, INR, Asia/Kolkata, financial year April-March, stores.
3. Mandi screens (dates dd-mm-yyyy, Indian number style, Mandi bill print).
4. Switches on every Mandi feature, the mandi tax account and %, Cash and UPI, Walk-in customer, 5 staff users.
5. Demo data, if you asked for it.
6. Two-step login off (laptop shop). Passwords for the 5 users saved in `.private/logins-sharma-mandi.txt` (only you can read it; never put it in Git or chat). Running again keeps the same passwords.

The 5 users are `owner@`, `cashier@`, `stockkeeper@`, `accountant@`, `ratemanager@` followed by `sharma-mandi.example.invalid`.

### N3. Open the shop

1. `bash deploy/dev.sh use sharma-mandi.localhost`
2. Restart the server: `Ctrl+C` in its terminal, then `bash deploy/dev.sh start`.
3. Open `http://sharma-mandi.localhost:18000/desk/shop-today`.
4. Log in as the Owner with the password from the logins file.

You should see **Shop today** with the buttons: New bill, Take payment, Goods arrival, Today's rates, Return goods, Wastage / stock count, Give back advance, Khata, Opening khata, Who did what.

### N4. Add the trader's data (as Owner)

Do these in this order; each needs the one before.

| Step | Where | What to fill | Check |
|---|---|---|---|
| 1. Items | Desk → Item → New | Name, unit (Kg), tick **Mandi weight item** | Item shows in Goods arrival and Today's rates |
| 2. Suppliers | Desk → Supplier → New | Name, phone | Shows in Goods arrival "Who sent the goods" |
| 3. Customers | Desk → Customer → New | Name, phone, **credit limit** (needed for khata) | Shows in New bill khata list |
| 4. Opening stock | Wastage / stock count → Count | What is in the shop today, per item | Owner approves; stock report shows it |
| 5. Today's rates | Shop today → Today's rates | Selling price per Kg for each item | Items appear in New bill |
| 6. Old khata balances (if any) | Shop today → **Opening khata** (Owner) | Date the old book closed, where the amounts come from (required), then each customer's amount, **Owes us** or **Paid ahead** → Save. Wrong amount: **Correct**, type the right amount and why (only the difference is added; history kept) | Khata now column and the customer's statement show it; a payment settles it |

### N5. Check it works (5 minutes, with small real-looking bills)

- [ ] **New bill** (Cash): 1 Kg of one item. Bill shows Goods total, **Mandi tax (6%)**, Total. Print it.
- [ ] **Goods arrival**: one item, weigh with and without crates; Owner approves; stock goes up.
- [ ] **Khata bill** for a customer with a credit limit, then **Take payment**; Khata total goes down.
- [ ] Log in once as each staff user: Cashier sees no buying price, Stock Keeper sees no customer money.
- [ ] Run the checks: `bash deploy/dev.sh test sharma-mandi.localhost erp_mandi` (security tests must pass; see part L).
- [ ] `dev backup`.

If any check fails, see part H, or ask the developer before entering more data.

### N6. Changing things later

| Need | How |
|---|---|
| Change mandi tax % | `bash deploy/dev.sh mandi-enable sharma-mandi.localhost 7` (new bills only; old bills keep their tax) |
| New staff member | Desk → User → New, give one Mandi role (Owner, Cashier, Stock Keeper, Accountant, Rate Manager) |
| Forgot a staff password | Owner/Administrator: Desk → User → the user → Reset password. Administrator: `bench --site SITE set-admin-password` in `dev shell` |
| Shop goes on the internet | Set up an email account in the shop first, then `bash deploy/dev.sh two-step sharma-mandi.localhost on` |
| Switch back to another shop | `dev use <other-site>`, then restart the server |

### N7. Never do

- Never use `veg`/`fruit` demo data in a real client's shop.
- Never share the logins file or the Administrator password in chat, Git or docs.
- Never delete a bill or a stock entry; use Return goods or Wastage / stock count instead.
- Never edit ERPNext's own code to change a shop; tell the developer.

Tested 2026-11-11: a new shop made with this command passed all screen tests, the security checks and the full demo script (13/13 steps).

## P. Offline bills (no internet at the counter)

| Need | How |
|---|---|
| Switch on / off for a shop | `bash deploy/dev.sh offline SITE on` (or `off`). Off by default. On for t018 now. |
| What works offline | **Save:** cash/UPI bills, Take payment, Goods arrival, Wastage / stock count, Today's rates. **Online only:** khata bills, approvals, returns, giving back advance, opening khata. |
| Opening screens offline | Works after the screen was opened **online once** on that device (and once after each update). Logging out removes the saved copies. An orange bar says "No internet"; numbers shown are the last saved ones. |
| What is waiting | Button at the bottom right of every screen: waiting / not accepted → Send now, Download, Drop. |
| Rules when sent later | Payments are dated the day they arrive. New rates start when they arrive. Arrivals and wastage wait for the Owner as usual. Anything older than 48 hours is refused. |
| Bill with no internet | Save as usual → orange "Kept on this device" with the total. No bill number or print until it is sent. |
| Internet back | Sent automatically (within 30 seconds), or press **Send now**. Green "sent and saved". |
| Not accepted (stock ran out, price changed, older than 48 hours) | Red list on the Counter → **Make again** (new bill) or **Drop** (write why). The Owner sees both in Who did what. |
| Many waiting (20 bills or 30 minutes) | Red warning. Get internet; press **Download** to keep a copy. Never clear browser data or log out with bills waiting. |
| Lost phone / cleared browser | Bills not yet sent are lost. Only a downloaded copy remains. |
| Logging out with entries not sent | They are **not** wiped: they stay on the device for that person and are sent when they log in again. Logout first tries to send them; with no internet logout is refused; otherwise it tells you how many are still waiting. |
| Browser closed while offline | Entries stay. When the internet is back you may have to log in again; then they are sent. |
| Automatic check (Claude or you) | `bash deploy/dev.sh check-offline test-newshop.localhost` — real Chrome, 9 checks (reopen offline, restart browser, logout offline, send once, lost answer). Makes 1–2 small bills on that shop. |

**Try it (5 minutes, t018):** open the Counter as the Cashier → in Chrome press F12 → Network → set **Offline** → make a 1 Kg cash bill → orange "Kept on this device" and "1 bill waiting" → set **No throttling** → within 30 seconds "sent and saved" → the bill is in Who did what. (Bills sent more than 10 minutes after they were made also say "made offline at …" there, and are dated at that time.) To see a refusal: offline, sell more than is in stock, go online → red "Not accepted" → Drop with a reason.

## O. Project status (2026-11-12)

**Done**

| What | Where to see it |
|---|---|
| Mandi tax on every bill: 6%, set per shop, the buyer pays | Counter total, printed bill ("Mandi tax (6%)"), Shop today "Mandi tax collected" |
| Plain screens for every daily job | Shop today buttons: New bill, Take payment, Goods arrival, Today's rates, Return goods, Wastage / stock count, Give back advance, Khata customers |
| Owner approves goods arrivals and wastage/counts | Shop today "Waiting for Owner" |
| Plain error messages on every Mandi screen (no Python errors) | Any wrong entry shows a short sentence |
| Opening khata: old balances on setup day, owes or paid ahead, with corrections (Owner) | Shop today → **Opening khata** |
| Optional **Note** box on bills, payments, rates and approvals; required reason where it matters | Notes show in **Who did what** |
| "Who did what": every sale, payment, refund, return, arrival, rate change and wastage/count, with who, when and reason (Owner only) | Shop today → **Who did what** |
| Demo shops hold only clean demo data | Vegetable shop (t018) and fruit shop (t055) |
| One command for a new client shop | Part N |
| Full demo rehearsal: 13 of 13 steps passed, each by the right person | Part F script |
| Offline: screens open and save with no internet (bills, payments, goods arrival, wastage/count, rates) | Part P |

**Demo rehearsal (run 2026-11-11 on a fresh shop)**

| # | Who | Step | Result |
|---|---|---|---|
| 1 | Owner | Open Shop today | Sales, mandi tax, khata due shown |
| 2 | Rate Manager | Today's rates: tomato ₹28 | Counter uses it at once |
| 3 | Stock Keeper | Goods arrival: 540 Kg with crates, 40 Kg empty, slip 510 | Real weight 500 Kg, waits for Owner |
| 4 | Owner | Approve the arrival | Stock +500 Kg |
| 5 | Cashier | Cash bill: tomato 5 Kg + onion 2 Kg | ₹200 + 6% = ₹212 |
| 6 | Owner | Khata bill: Sharma, potato 10 Kg | ₹233.20 on the khata |
| 7 | Cashier | Take payment: Sharma ₹500 UPI | Paid against the oldest bill |
| 8 | Owner | Return 1 Kg tomato (good) | ₹29.68 given back, stock +1 |
| 9 | Stock Keeper | Wastage 3 Kg tomato | Waits for Owner |
| 10 | Owner | Approve wastage | Stock −3 |
| 11 | Owner | Sharma's khata statement | Closing balance shown |
| 12 | Owner | Shop today again | All numbers updated |
| 13 | Cashier | Try to approve | Refused |

**Later (in this order unless you change it)**

1. **Your browser check of offline** (part P), on a laptop and on an Android phone.
2. Sync and recovery tests (T-029), then the offline part of the security and error reviews (T-030/T-031).
3. Check the rules with real traders (T-057), then a pilot shop (T-058, T-032).

**Open questions for traders:** commission or other charges on the bill; the exact mandi tax rate per mandi/state.

**Housekeeping**

- The test shop `test-newshop.localhost` (made while testing part N) is still on the laptop. Delete it when you no longer need it (ask Claude, or `bench drop-site test-newshop.localhost` inside `dev shell`).
- Code is **not committed**. When you are ready, commit in `frappe-bench/apps/erp_mandi` and in `erp-platform`. Claude never commits.
