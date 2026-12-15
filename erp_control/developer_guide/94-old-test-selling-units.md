<!-- changed: 2026-12-15 · part: Old notes (kept for reference) -->
# Old: how to test selling units (T-095)

> Kept as written for T-095 (Dozen, Crate, per-unit rates).

## T-095 Selling units: full test

Tests selling one item by Kg, Crate, Dozen and other units, with **one stock in Kg**.
Released in **v0.1.8** (7 Dec 2026). Do the sections **in order (A → I)**: later steps use the prices, bills and stock from earlier ones.

Every step has **Do** (what to click or type) and **See** (what should happen). If you see something else, write the step code (e.g. "C4") and what you saw in the Results table at the end.

Menu names below are the **side menu** (Daily work / Money & returns / Reports / Setup).

---

## 0. Get ready

1. Terminal in `erp-platform`: `bash deploy/dev.sh up` → wait for **"Dev server started in the background"** → `bash deploy/dev.sh refresh demo`.
2. Browser: **http://demo.deskanion.localhost:18000** → **Cmd+Shift+R** → sign in as **Owner**.
3. Set these prices in **Today's rates → Per Kg** and save:

   | Item | Per Kg |
   |---|---|
   | Tomato | ₹26 |
   | Onion | ₹30 |
   | Banana | ₹100 |

4. Check **Setup → Shop settings**: mandi tax (aadat) is **6%** and **Keep stock** is **ON**.
5. **Reports → Stock on hand**: write down the stock. The expected results below count from these numbers.

   | Item | My starting stock |
   |---|---|
   | Tomato | **T = ____ Kg** (must be at least 70) |
   | Banana | **B = ____ Kg** (C8 needs 0; if not 0, see C8) |

6. **Annapurna Restaurant** is close to its credit limit (₹9,385 of ₹10,000). Before section E: **Customers → Annapurna Restaurant → raise the credit limit** (e.g. ₹50,000), or E3 will be refused.
7. Keep a private window ready for the Cashier (I3).

---

## A. Selling units (Setup → Shop settings → card "Selling units")

| Step | Do | See |
|---|---|---|
| A1 | Just look at the card. | Units Dozen, Crate, Piece, Box, Bag, Bunch, each with a size in Kg. A size you never changed has the tag **"Starting value"** (built-in: Dozen 1.5, Crate 18, Piece 0.25, Box 10, Bag 50, Bunch 0.5). A size you changed has **"Your size"**. |
| A2 | Crate size → **20** → **Save units**. | Crate **20 · "Your size"**. **Setup → Who did what**: newest entry **"Unit sizes changed"**. |
| A3 | "Add a unit": **Small crate**, size **8** → Save units. Then try a name with no size → Save. | New row **Small crate · 8**. With no size: *"Type the new unit's name and its size."* (If "Small crate" already exists, the row just shows 8.) |
| A4 | "Add a unit": **CRATE** (capitals), size **25** → Save units. Then set Crate back to **20** → Save units. | Still **one** Crate row (showing 25, then 20). No second "CRATE". **Crate must be 20 before going on.** |
| A5 | "An item's own size": Item **Banana**, Unit **Crate**, size **18** → **Save item size**. | List shows **"Banana · 1 Crate = 18 Kg"**. |
| A6 | **Weight check (%)** = **30**; switch **"Sell by every unit, even without a price for it"** **OFF** → Save units → Cmd+Shift+R. | Still 30 and OFF after reload. |

---

## B. Prices per unit (Daily work → Today's rates)

Tabs along the top: **Per Kg, Per Crate, Per Dozen, Per Bunch …**

| Step | Do | See |
|---|---|---|
| B1 | **Per Crate**: Tomato **480**, Onion **550**. Don't save yet. | Each row hints **"1 Crate ≈ 20 Kg"**. |
| B2 | **Per Dozen**: Banana **60**. Click Per Crate → Per Dozen → Per Crate. | All three prices are still typed in. A hint lists the tabs with unsaved prices. |
| B3 | **Save new rates**. | **"3 new rates saved"**; saved list shows **₹480 / Crate**, **₹550 / Crate**, **₹60 / Dozen**. |
| B4 | **Per Kg** tab. | Tomato still **₹26**, Onion **₹30**. Unit prices never change the Kg price. |
| B5 | Per Kg: Tomato **0** → Save. | **"Kg price must be more than 0"**. Nothing saved. |
| B6 | **Per Bunch**: Banana **0** → Save. | **"Same as before, nothing new to save"** (0 means "stop" only for a unit that had a price; see D1). |

---

## C. New bill with units (Daily work → New bill)

| Step | Do | See |
|---|---|---|
| C1 | Add Tomato, then Banana, then Carrot; look; remove them. | Tomato: unit box **Kg / Crate**. Banana: **Kg / Dozen**. Carrot: **no unit box** (no unit price). |
| C2 | Tomato · **Crate** · qty **2**, no weight. **Keep the line.** | **"Not weighed: about 40 Kg goes out of stock"**; line **₹960**; total **₹1,017.60** (960 + 6%). |
| C3 | Second line: Tomato · Crate · qty **1** · weight **23**. **Keep it.** | No warning (23 is within 30% of 20). |
| C4 | On the C3 line, weight **12**; look; set back to **23**. | **Amber** note *"Check the weight… usually about 20 Kg"*. It does not block saving. (Red is only for lines that can't be saved.) |
| C5 | New Tomato Crate line, qty **1.5**; look; remove the line. | **"Crate is sold in whole numbers"**. |
| C6 | New Tomato Crate line, **amount ₹1,100** (no qty); look; remove the line. | Qty becomes **2** (₹1,017.60 is the most that fits in ₹1,100). |
| C7 | Bill now has only the C2 and C3 lines → **Cash** → **Save**. **Write down the bill number.** Then Reports → Stock on hand. | Tomato = **T − 63 Kg** (40 estimated + 23 weighed). |
| C8 | New bill → Banana · **Dozen** · **3** → Cash → Save. | Amount **₹190.80**. If B = 0: refused, **"Only 0 Kg of Banana in stock"**. If B > 0: it saves and Banana goes down by 4.5 Kg (3 × 1.5). |
| C9 | Shop settings → **Keep stock OFF** → New bill → Banana · Dozen · 3 → Cash → Save → **Keep stock ON** again. | Saves at **₹190.80**; no stock moves. |

---

## D. Stop a unit / "Sell by every unit"

| Step | Do | See |
|---|---|---|
| D1 | Today's rates → Per Dozen → Banana **0** → Save. | Row shows **"Stopped: not sold by Dozen"**. |
| D2 | New bill → Banana; look; remove. | No **Dozen** in its unit box. |
| D3 | Shop settings → "Sell by every unit…" **ON** → Save units → New bill → Tomato, then Banana. | Tomato also offers **Dozen ₹39.00 "(Kg price × size)"**. Banana still has no Dozen (stopped stays stopped). |
| D4 | Switch **OFF** → Save units → New bill → Tomato. Remove lines, don't save. | Tomato's Dozen is gone. |

---

## E. Khata book by Crate (Daily work → Khata book → New sales)

| Step | Do | See |
|---|---|---|
| E1 | Item **Onion**. | A **Unit** box appears; the nag switch is on the same row, on the right. |
| E2 | Unit → **Crate**. | **Rate for all** fills **₹550**; column title **"Quantity (Crate)"**. |
| E3 | Gupta Hotel qty **5**; Annapurna **amount ₹3,000** only (no qty). | Total **₹5,750** + tax. (If refused for credit limit, see 0.6.) |
| E4 | Type **560** in the **Rate for all** box (not in a row) → **Save all**. | Confirm says **"Today's Crate rate for Onion will change from ₹550 to ₹560"** → confirm. Today's rates → Per Crate: Onion **₹560**; Per Kg still **₹30**. |
| E5 | Khata book → **Customer bills** → Gupta Hotel, then Annapurna. | Gupta: **"Onion 5 Crate × ₹560"**. Annapurna: **"without weighing"**, not "1 Crate". |
| E6 | Khata book → **Sales report** tab, today. | **Onion Crate** and **Onion Kg** are separate rows. |
| E7 | New sales → Onion · Crate · any customer · qty **2.5**. Don't save; clear the row. | **"Crate is sold in whole numbers"**. |

---

## F. Returns (Money & returns → Return goods)

| Step | Do | See |
|---|---|---|
| F1 | **By bill** → the C7 bill. | Lines **"Sold 2 Crate"** and **"Sold 1 Crate (23 Kg)"**: the weighed line shows its weight. |
| F2 | On the **1 Crate (23 Kg)** line return **1**, condition **Good** → Save. Then Stock on hand. | Saves (this used to fail with "appears more than once"). Tomato = **T − 40 Kg** (T − 63 + 23). |
| F3 | **By customer** → Gupta Hotel. | Row **"Onion · Can return 5 Crate"**, separate from any Onion Kg row. |
| F4 | Return **2** Crate, Good → Save. Check Khata book → Customer bills → Gupta Hotel. | **₹1,120 + 6%** taken off Gupta Hotel's khata. |

---

## G. Printed bills

| Step | Do | See |
|---|---|---|
| G1 | Shop settings → Hindi item names → **Show Hindi names ON**, printed bills **Hindi** → print the C7 bill. | **"2 क्रेट"**, **"1 क्रेट (23 किलो)"**; column **वजन/मात्रा**. |
| G2 | Printed bills → **English** → print again. | **"2 Crate"**, **"1 Crate (23 Kg)"**; nag column **"Nag (crates/bags)"**. |
| G3 | Open the bill's own page (Money & returns → All bills) → printer icon. | **No** "Some required Company details are missing" pop-up. |

---

## H. Reports and Shop menu

| Step | Do | See |
|---|---|---|
| H1 | Reports → **Daily sales** → Show **By item** → today. | **Tomato Kg** and **Tomato Crate** are separate rows; Crate row: **sold 3, returned 1**. Headers readable, table full width on a laptop screen. |
| H2 | Reports → **Stock on hand**. | Tomato **"≈ … Crate"** in **"About (usual sizes)"** = stock ÷ 20 (e.g. 634 Kg → ≈ 31.7 Crate). |
| H3 | Daily work → **Shop menu** with Keep stock ON, then OFF, then ON again. | **"Stock left in the shop"** shows only when ON. |
| H4 | *Next morning, before any bill:* make one return, then open the Shop menu. | **Sold today ₹0.00** and the line **"Returns today ₹… · Net −₹…"**. Never a negative "Sold today". |

---

## I. Admin panel, Cashier, offline

| Step | Do | See |
|---|---|---|
| I1 | **http://admin.deskanion.localhost:18000** → Shops → **Demo** → **Unit sizes**: Crate **18** → **Send changes**. Reload shop's Shop settings. | Crate still **20 · "Your size"** (the shop's own size wins). |
| I2 | Shop settings → empty the Crate size box → Save units. | Crate **18 · "Set by support"**. Type 20 again afterwards if you will repeat tests. |
| I3 | Private window → sign in as **Cashier**. | No **Setup** group; New bill can sell Tomato **1 Crate**; no way to change sizes. |
| I4 | Terminal `bash deploy/dev.sh offline demo.deskanion.localhost on` → reload New bill → Tomato 1 Crate (note total) → DevTools → Network → **Offline** → Cash → Save → back **online**, wait. | Bill saved with the **same total**; offline list shows **"1 Crate Tomato"**. Then `… offline demo.deskanion.localhost off`. |

---

## Results

| Section | Pass / Fail | What I saw (if failed) |
|---|---|---|
| A1–A6 | | |
| B1–B6 | | |
| C1–C9 | | |
| D1–D4 | | |
| E1–E7 | | |
| F1–F4 | | |
| G1–G3 | | |
| H1–H4 | | |
| I1–I4 | | |

When all pass, T-095 can be closed.
