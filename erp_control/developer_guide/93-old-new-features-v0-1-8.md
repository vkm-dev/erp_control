<!-- changed: 2026-12-15 · part: Old notes (kept for reference) -->
# Old: new features in v0.1.8 and how to test them

> Kept as written for release v0.1.8.

## New since v0.1.7: what each feature does and how to test it

**Releases:** v0.1.7 (4 Dec 2026) → **v0.1.8 (7 Dec 2026)** has everything below except the last section ("Fixed on 8 Dec").
**Production** has these features only once v0.1.8 is deployed there. Check before showing a client (see `DEMO-TODAY-CHECKLIST.md`).

- **Part 1**: the list in plain words, to read out to a client.
- **Part 2**: one test per feature: **Where**, **Do**, **See**.
- **Selling units (Crate/Dozen)** has its own full test: `TEST-T095-SELLING-UNITS.md`. It is not repeated here.

---

## 0. Get ready (5 minutes)

1. Terminal in `erp-platform`: `bash deploy/dev.sh up` → wait for **"Dev server started in the background"** → `bash deploy/dev.sh refresh demo`.
2. Browser: **http://demo.deskanion.localhost:18000** → **Cmd+Shift+R** → sign in as **Owner**. Other sign-ins (Cashier, Accountant): `.private/logins-demo.txt`.
3. Set this data first. The examples use it:

| Where | Set |
|---|---|
| Daily work → Today's rates → Per Kg | Tomato **₹26**, Onion **₹30** → Save new rates |
| Setup → Shop settings | Mandi tax (aadat) **6%** |
| Money & returns → Customers | **Gupta Hotel** and **Annapurna Restaurant** exist; raise Annapurna's **credit limit** (it is at ₹9,385 of ₹10,000) |

---

## Part 1. What is new (plain words for the client)

| # | Feature | In one line |
|---|---|---|
| 1 | Many payments at once | Khata book → **Payments**: tick the customers who paid today, type each amount, save once. |
| 2 | Select all + last receipt | Print every khata bill in one go; each bill shows the customer's last payment. |
| 3 | Aadat / tax report | Day by day: bills, goods sold, aadat, aadat given back on returns, net; split Cash / UPI / Khata. |
| 4 | Type the money, get the weight | Customer says "₹500 of tomato": type 500, the Kg is worked out (aadat included). |
| 5 | Nag (crates/bags) | Note how many crates/bags went with a khata line; printed with a total. |
| 6 | Labour, crate, transport charges | Added to a bill or a khata customer; no aadat on them; crates given and returned are tracked. |
| 7 | Paper-style bill in Hindi | Bill total, old balance, paid, total due, last receipt, in Hindi or English. |
| 8 | Bill numbers by the GST rule | `DM/26-27/00001`: at most 16 characters, a new series every 1 April. |
| 9 | Sell one item in many units | Banana by Kg, Dozen and Crate, each with its own price; **one stock in Kg**. |
| 10 | Shorter side menu | 4 groups; each role sees only what it uses. |
| 11 | Honest Shop menu | "Sold today" never negative; returns on their own line; no stock list if the shop doesn't keep stock. |
| 12 | Slips on A4 | No roll printer? Print bills as narrow slips, 2 or 3 across an A4 page, with cut lines. |
| 13 | Faster busy screens | Big bills, Khata save and the Shop menu ask the database far fewer times. Nothing looks different. |

---

## Part 2. Test each feature

### 1. Many payments at once
- **Where:** Daily work → **Khata book** → tab **Payments** (or Alt+4).
- **Do:** "Search or click to tick customers" → tick Gupta Hotel and Annapurna → **Add ticked**. Gupta **1000 Cash**; Annapurna **500 UPI**, ref **12345** → **Save 2 payments** → confirm.
- **See:** before saving, each row shows the balance now and the footer says **Total ₹1,500 · Cash ₹1,000 · UPI ₹500**. After saving: **"Payments saved"**, and both balances are lower.
- **Safety:** type **abc** as one amount → Save. **Nothing** is saved and the message names the row.

### 2. Select all + last receipt
- **Where:** Khata book → **Customer bills** → today.
- **Do:** tick **Select all**, untick one customer (the box shows "part ticked"), tick it again → **Print ticked**.
- **See:** every bill prints with Bill total, Old balance, Paid / returned, Total due, and **"Last receipt: ₹1,000 · <date>"** for Gupta Hotel (from test 1). No "Last receipt" line for a customer who never paid.

### 3. Aadat / tax report
- **Where:** Reports → **Aadat / tax report**. Its title uses the shop's own word, e.g. "Aadat report".
- **Do:** click **Today**, **Last 7 days**, **This month**.
- **See:** one row per day plus a totals row. Check: goods ₹1,000 → aadat ₹60. Today's **Net** equals the aadat on the Shop menu.

### 4. Type the money, get the weight
- **Where:** Daily work → **New bill**.
- **Do:** Tomato, leave the quantity empty, **Amount 551.20**. Then try **100**.
- **See:** 551.20 → **20 Kg** (20 × 26 = 520 + 6%); total exactly **₹551.20**. 100 → about **3.628 Kg**, total **₹100.00**.

### 5. Nag (crates/bags)
- **Switch on:** Shop settings → card **"Sell by nag (crates/bags) in Khata book"** → ON.
- **Where:** Khata book → **New sales**.
- **Do:** Onion. Gupta Hotel: weight **50**, rate 30, Nag **2**. Annapurna: Nag **3**, **amount ₹2,000** only (a lot, not weighed). Save all.
- **See:** Customer bills and the print show a **Nag (crates/bags)** column and a **Nag total**; the Kg total leaves out the unweighed lot.
- **On purpose:** a rate per nag without weight is refused with *"Price per crate? Choose Unit Crate"* (selling by crate is feature 9).

### 6. Labour, crate and transport charges
- **Switch on:** Shop settings → **Labour, crate and transport charges** → ON, **Price of one crate ₹50** → save.
- **Khata:** Khata book → Customer bills → Gupta Hotel → **Charges**: Labour **20**, Transport **30**, Crates given **2** → Save. **See:** +**₹150**, no aadat on it, **"Crates with you: 2"**. Then Charges → Crates returned **1** → **See:** −₹50, "Crates with you: 1".
- **Counter:** New bill → Tomato 10 Kg → **+ Charges** → Labour **20** → Cash → Save. **See:** **₹295.60** (260 + 15.60 aadat + 20). Aadat is on goods only.
- **Safety:** you can't return more crates than are out.

### 7. Paper-style bill, Hindi / English
- **Where:** Shop settings → **Hindi item names** → Show Hindi names ON → printed bills **Hindi**.
- **Do:** print a khata bill (Customer bills → Print ticked).
- **See:** **बिल राशि, पिछला बाकी, जमा रकम, कुल बाकी, अंतिम जमा**, with charges by name. Switch to **English**, print again: the same lines in English.

### 8. Bill numbers (admin panel)
- **Where:** **http://admin.deskanion.localhost:18000** → Shops → **Demo** → **Bill number format**.
- **See:** two styles, slash `DM/26-27/00001` and dash `DM-2627-00001`; returns `…CN…`, receipts `…R…`; at most 16 characters. Shop settings → **Bill numbers** shows a read-only sample.
- **Do:** change the style → **Send changes**. **See:** it says whether it starts **now** or **from 1 April**. Old numbers never change.

### 9. Sell one item in many units
Full test: **`TEST-T095-SELLING-UNITS.md`** (sections A–I).

### 10. Side menu per role
- **Do:** look as **Owner**, then **Cashier** and **Accountant** in a private window.
- **See:** Owner has 4 groups (Daily work, Money & returns, Reports, Setup). Cashier has no Setup. Accountant keeps Payments and All bills.

### 11. Honest Shop menu
Covered by `TEST-T095-SELLING-UNITS.md` **H3** (stock line) and **H4** (a day with only a return).

### 12. Slips on A4
- **Khata:** Khata book → Customer bills → **Paper: 3 slips across** → tick 6 customers → Print ticked. **See:** 3 narrow slips across, about 6 per page, each with the shop heading and dotted cut lines; no slip split between columns.
- **Counter:** after saving a bill → **Print slip (A4, cut)**. **See:** a narrow bill at the top left with cut lines. The next **Print** remembers "slip" on this computer.

### 13. Faster screens
Nothing to click. A 20-line bill, a 30-row Khata save and the Shop menu should feel quick.

---

## Fixed on 8 Dec (dev only, not in v0.1.8)

| What | Test | See |
|---|---|---|
| Item list cut off at the bottom of a long bill | New bill → add **8+ lines** so the empty line is near the bottom of the screen → click **Type item name**. | The list opens **upwards** and shows many items; nothing hidden below the screen. Near the top it still opens downwards. |
| Report headers cut ("Mandi tax given …") | Reports → Aadat / tax report, Daily sales (both views), Stock on hand, Balance due. | On a laptop screen the table fills the full width and every header is readable. Shorter headers: **Given back, Cash bills, UPI bills, Khata bills, Returned ₹, Amount (no tax)**. On a narrow window the table scrolls sideways instead of squeezing. |

---

## Open points
- **Hindi unit words** (क्रेट, दर्जन, गड्डी…) are a draft: a native speaker should check them.
- **Bill number format**: a CA should confirm it.
- **Aadat accounting**: the 6% is booked as money owed to the mandi ("Mandi Fee Payable"). The first shop says it is **their own income**. To be decided with the owner (see `DEMO-TODAY-CHECKLIST.md`).
