<!-- changed: 2026-12-15 · part: Old notes (kept for reference) -->
# Old: shop meeting checklist (8 Dec 2026)

> Kept as written. The current version is chapter **Showing the product to a new client (demo)**.

## Shop meeting: 8 Dec 2026, checklist

Short version of `DEMO-CHECK-NEW-FEATURES.md` and `TEST-T095-SELLING-UNITS.md` for the meeting.

## Before you leave (30 minutes)

- [ ] **The live site has v0.1.8.** Open the shop you will show and check: side menu has **Reports → Aadat / tax report**, Today's rates has a **Per Crate** tab, and Khata book has a **Payments** tab. If any is missing, the release isn't deployed: show these on your laptop (dev) instead.
- [ ] Shop settings → **tax name = "Aadat"** (so bills and reports say Aadat, not Mandi tax) and **6%**.
- [ ] **Today's rates** set: Tomato, Onion, Potato per Kg; **Tomato per Crate**; **Banana per Dozen**.
- [ ] Crate size **20 Kg** (Shop settings → Selling units). Weight check 30%.
- [ ] **Hindi names ON**, printed bills **Hindi** (switch to English if the owner prefers).
- [ ] Charges ON, crate price set; Nag ON.
- [ ] Two khata customers with room under their **credit limit** (Annapurna is near its limit: raise it).
- [ ] One Owner window and one **Cashier** window (private) already signed in.
- [ ] Laptop: full-screen browser, zoom 100% or more so the reports are readable.
- [ ] Printer/PDF works: print one slip on A4 before you go.

**Avoid on the live site until the 8 Dec fixes are released:** bills with more than ~6 lines (the item list can open below the screen) and a small window on reports (headers get cut).

## Demo flow (about 15 minutes)

| # | Show | Say |
|---|---|---|
| 1 | **Shop menu** | Today's sales, aadat, khata due, stock: one screen. |
| 2 | **Today's rates**: Kg price, then the **Per Crate** tab | One price per Kg, a separate price per crate or dozen. Stock stays in Kg. |
| 3 | **New bill**: type **₹500** of tomato | The weight is worked out, aadat included. |
| 4 | Same bill: Tomato **2 Crate**, then 1 Crate weighed **23 Kg** | Weighed or not; amber hint if a crate's weight looks wrong. |
| 5 | **+ Charges**: labour ₹20 → Save → **Print slip (A4, cut)** | No aadat on labour; slips work without a roll printer. |
| 6 | **Khata book → New sales**: Onion by **Crate** for 2 hotels, Nag noted | The evening khata in one sheet. |
| 7 | **Khata book → Payments**: two customers pay, one save | Evening collections in one go. |
| 8 | **Customer bills → Select all → Print** (Hindi, 3 slips across) | Paper-style bill with old balance, total due, last receipt. |
| 9 | **Return goods**: return 1 crate from today's bill | Khata and stock correct themselves. |
| 10 | **Reports → Aadat / tax report** (This month), **Stock on hand** "≈ Crate" | Your aadat by day; stock in Kg with crates as a guide. |
| 11 | **Cashier window**: side menu | Staff see only billing, no settings, no money reports. |

**Don't show live:** bill number format changes, panel settings, Keep stock ON/OFF, offline mode.

## Ask the owner (this decides the next work)

Your aadat (6%) is shown correctly on bills and reports. In the books, though, it is kept as money owed to the mandi, not as the shop's income. Before changing that, ask:

1. **The farmer's money:** when do you pay the farmer or the sender: on arrival at a fixed price, or after the goods are sold (sale value − aadat − expenses)?
2. **Farmer slip (patti):** do you give the farmer a written slip of what sold, at what rate, and what was deducted? On paper today?
3. **Deductions from the farmer:** hammali, tulai, transport, bardana (bags), crate hire. Which ones, and how much?
4. **Government mandi fee (mandi shulk):** is it paid separately on top of your 6%? Who pays it, the buyer or you?
5. **Lots:** do you need to see each farmer's lot separately (sold, left, wastage), or is one stock per item enough?
6. **Own purchases:** do you also buy goods outright and sell them (no aadat)? What share of your business is that?

Write the answers down. They decide whether the next work is an accounting setting ("aadat is our income") or a full farmer-settlement (patti) feature.
