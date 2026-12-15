<!-- changed: 2026-12-15 · part: Old notes (kept for reference) -->
# Old: staging checklist (release with erp_mandi v0.1.4)

> Kept as written for that release. Use it as a pattern for the next staging check: owner, cashier, uploads, settings, panel, backups, clean up, then production.

## Staging checklist before production (release with erp_mandi v0.1.4, erp_control v0.1.5)

Covers both releases since the last production deploy: the 2026-12-02 changes (rounded total, change mobile,
Settings window, …) and the 2026-12-03 changes (customers from Excel, backups).
Tick each box. If a **must** item fails: do not deploy to production; tell Claude what you saw.

**Before you start**
- Two browsers (e.g. Chrome + Safari, or Chrome + a private window) and one phone.
- Sign-ins on `stg-demo`: the Owner and one Cashier (Shop menu → Staff shows them; add a Cashier if there is none).
- After every deploy press **Cmd+Shift+R** once.
- Test files in this folder:
  - `1-good-3-customers.xlsx`: 3 new customers.
  - `2-problems.xlsx`: 5 bad rows and 2 good ones.
  - `3-hundred-customers.xlsx`: 100 customers with old balances.
- Every test customer's name starts with "Test", so they are easy to find.

---

## A. Server steps (staging)

```bash
# Mac
cd ~/Documents/Projects/erp/erp-platform && bash deploy/release.sh --dry-run   # should list erp_mandi and erp_control
bash deploy/release.sh
# staging server
cd /opt/deskanion-erp/erp-platform && git pull --ff-only && bash deploy/server/erp.sh build latest   # write down the name, e.g. 2026.12.04-1
bash deploy/server/erp.sh copy-from-production SHOP      # optional: practise on a copy of a real shop
bash deploy/server/erp.sh deploy 2026.12.04-1
bash deploy/server/erp.sh test demo                      # must end OK
```

- [ ] **must** deploy ends with PASS, test demo ends with OK

## B. Owner (sign in on stg-demo as Owner)

**1. Rounded total** (Shop menu → Shop settings → Rounded total)
- [ ] Off at first. Switch it on → message "Cash and UPI bills now show a rounded total"
- [ ] The sample bill shows "Rounded total" under Bill total
- [ ] Switch off and on again → Shop menu → Who did what shows "Rounded total switched"

**2. Counter with Rounded total on** (Shop menu → New bill)
- Test data: an item with a rate that has paise, e.g. set **Today's rates** for Tomato to **₹22.70**, then bill **3** kg = ₹68.10. If mandi tax is on, the total changes; any total with paise works.
- [ ] **must** Cash: "Rounded total ₹69" shows next to Bill total. UPI: shows too. Khata: does not show
- [ ] A total without paise (e.g. 2 kg × ₹34 = ₹68.00): no extra line
- [ ] Save the cash bill → the "Bill saved" message shows the rounded total
- [ ] Print / PDF of it: "Rounded total" under Bill total; "Paid by" shows exact ₹68.10
- [ ] Email the bill (to your own email): the email shows the rounded total
- [ ] A khata bill and a return, printed: no Rounded total line

**3. Printed bill heading:** on any printed bill, labels are bold with a colon and the value right beside them
- [ ] done

**4. Customer page** (Shop menu → Customers → open any customer)
- [ ] Top card: Balance due or Paid ahead, Mobile, and "Stopped" if stopped
- [ ] On a Khata book shop: no "credit limit" line
- [ ] No "Address & Contact" tab
- [ ] **must** Change mobile: try `98765 43210`, then `+91 98765 43211`, then `098765 43212`. All are accepted
- [ ] Try `12345` → an error message
- [ ] Who did what shows only the last 4 digits (…3212)
- [ ] Customer search (in New bill, Khata) finds the customer by the new number
- [ ] A new shared khata statement asks for the new last 4 digits
- [ ] A customer with no mobile shows **Add mobile**
- [ ] **Take payment** from the customer page has the customer filled in

**5. Khata book → Sales report** (all 3 views)
- [ ] Top line: Goods + tax = Khata sales (and "returned" and Net if there were returns)
- [ ] The Customers and Days views have Amount, tax and Total columns
- [ ] **must** Same dates: Khata sales = Customer bills "Bought"; Net = Daily sales report "On khata"
- [ ] The customer picker shows mobile and due; searching by mobile works

**6. Returns (by customer):** each name shows "₹ X due" or "paid ahead"
- [ ] done

**7. Today's rates:** change one rate and press Save new rates. It shows at once, without "Not changed today", and still shows after about 3 seconds
- [ ] done

**8. Opening khata:** type an amount for one customer and press Save all. The message appears under the table, next to the button
- [ ] done

**9. Wastage (Stock check)**
- [ ] Stock keeping off (Shop settings) → "Stock keeping is off"
- [ ] Stock on, nothing in stock → "Nothing in stock yet", search box hidden. Switch stock back as it was.

**10. Payments** (Payments list → menu → Full payment form)
- [ ] Only Receive / Pay offered
- [ ] Choose Pay → the box stays on Customer, no "Insufficient Permission for Supplier"
- [ ] The customer list shows name · phone · due

**11. Reports → Print / PDF:** only Orientation is offered; the PDF opens without asking for a letter head
- [ ] done

## C. Customers from Excel (Owner) — new

**12. Format**
- [ ] Customers list → **Upload from Excel** → **Download Excel format**
- [ ] The file has the sheet "Customers - max 300 at a time", a grey example in row 2 and a "How to fill" sheet

**13. Good file:** choose `1-good-3-customers.xlsx`

| Row | Name | What it tests |
|---|---|---|
| 3 | Test Ramu Sabji | name only |
| 4 | Test Shyam Traders | mobile with a space, address + city + state, credit limit 5000, old balance ₹1,500 dated 25-11-2026 |
| 5 | Test Geeta Fruits | mobile with +91, address without city (city filled from the address: "Okhla Mandi"), paid ahead ₹200 |

- [ ] **must** Shows 3 green **New** rows. The example row is not listed. Button reads **Add 3 customers**
  - On a Khata book shop, row 4 says "Credit limit not used on this shop", which is correct.
- [ ] **must** Press Add → "Adding…" → "3 customers added … 2 old khata balance(s) added"
- [ ] **must** Choose the same file again → all 3 "Already there", nothing to add

**14. The new customers**
- [ ] Test Shyam Traders: the "Mobile and address" section shows 9876511111 and "Shop 7, Azadpur Mandi, New Delhi, Delhi"; top card shows Balance due ₹1,500
- [ ] Test Geeta Fruits: Paid ahead ₹200
- [ ] Opening khata page shows both amounts, with the date 25-11-2026 for Shyam
- [ ] Who did what: "Customers added from Excel: 3 added, 0 already there, 2 old khata balance(s) from 1-good-3-customers.xlsx"

**15. Problem file:** choose `2-problems.xlsx`
- [ ] **must** Shows 5 red **Problem** rows, each with its reason, and **no Add button**:
  - Bad Mobile: write 10 digits
  - City Only: city without an address
  - Future Date: date in the future
  - Paise: at most 2 digits after the point
  - "test twice": same name as row 7
- [ ] Nothing was added: search Customers for "Test Fine Row" finds nothing

**16. Opening khata button:** Opening khata → **Upload customers from Excel** opens the same box
- [ ] done

## D. Cashier (sign in as Cashier in the second browser)

**17. Customer with an address** (this failed before the fix)
- [ ] **must** New bill → Khata → customer **Test Shyam Traders** → 1 item → Save. The bill saves
- [ ] Print it: the customer's address is on the bill

**18. Cashier limits**
- [ ] Customers list: no **Upload from Excel** button
- [ ] Customer page: no Change mobile button; Take payment works
- [ ] Payments list menu: no "Full payment form"

**19. Counter**
- [ ] Cash mode, type a khata customer's name, press **Switch to Khata**: it works on the **first** click
- [ ] On the phone: each box has a small name above it (Item / Quantity / Amount); ✕ is in line with the boxes

## E. Big upload while the cashier bills — new

**20.**
- [ ] Browser 1 (Owner): Upload from Excel → `3-hundred-customers.xlsx` → 100 New → press Add. "Adding…" shows
- [ ] **must** While it says "Adding…", in browser 2 (Cashier), make and save a **cash bill**. It saves normally: no long wait, no "try again"
- [ ] Close the upload box before it finishes. After about 3 minutes refresh Customers: "Test Bulk 001" … "Test Bulk 100" are there (search "Test Bulk")
- [ ] Who did what shows "100 added …"

## F. Settings window (any staff member: avatar → Settings)

**21. Tabs:** only Profile, Appearance, Keyboard shortcuts, My shop. Profile has no Middle name or Username
- [ ] done

**22. Appearance**
- [ ] Light/dark works
- [ ] My text size → Large: the screen reloads larger for this person only (the other browser's user is unchanged)
- [ ] "Same as the shop" brings it back
- [ ] Mute sounds stays as set after a reload

**23. Keyboard shortcuts:** "Mandi screens" keys show first
- [ ] done

**24. My shop**
- [ ] Shows the shop name, your sign-in and `support@` with your real domain (not example.invalid)
- [ ] **must** Sign in as the same user in the second browser. Press **Sign out other devices** in the first. The second is signed out, the first stays, and Who did what shows it

**25. Sidebar (wide screen)**
- [ ] Fold the sidebar and reload: it opens in full again
- [ ] On the phone it is still the slide-in menu

## G. Admin panel (staging admin site)

**26. Rules page:** these rules show:
- Change mobile
- Sign out other devices
- Rounded total
- the khata totals rule
- the two deploy rules
- **Only the Owner adds customers from Excel**
- the backup rule saying "twice a day … kept 15 days"
- [ ] done

**27. Privacy page:** `/privacy`, "Backups" row: "made twice a day and kept 15 days; weekly backups 10 weeks; monthly about one year"
- [ ] done

## H. Backups (staging server)

**28.**
```bash
bash deploy/server/erp.sh backup      # must print "off-server copy: …/manual/…" and PASS (no "second copy" line: Drive is off)
bash deploy/server/erp.sh check       # must end PASS
```

- [ ] **must** both PASS

## I. Clean up staging
- [ ] `bash deploy/server/erp.sh drop-copy SHOP` if you made a copy in A (real data must not stay on staging)
- The "Test …" customers on stg-demo can stay; they are test data.

---

## J. Production (only when every **must** above passed)

```bash
cd /opt/deskanion-erp/erp-platform && git pull --ff-only && bash deploy/server/erp.sh deploy 2026.12.04-1   # same name as staging, in the evening
bash deploy/server/erp.sh check                 # PASS
bash deploy/server/erp.sh install-cron          # must list a line: 0 14 * * * … backup --midday
```

- [ ] Open one shop on a phone; make no test bills on real shops
- [ ] Oracle → bucket **deskanion-erp-backups-production** → Policies → Lifecycle policy rules:
  - change rule `daily` to **15** days
  - add a rule `midday`: prefix `midday/`, Delete after **7** days
- [ ] Next day after 14:00: `rclone --config /opt/deskanion-erp/secrets/rclone.conf lsf oci:deskanion-erp-backups-production/midday/` shows a file; `erp.sh check` PASS

If something breaks on production: `bash deploy/server/erp.sh rollback` (old version back, data kept).
