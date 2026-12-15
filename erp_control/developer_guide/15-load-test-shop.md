<!-- changed: 2026-12-15 · part: Laptop and demos -->
# Load-test shop: will it stay fast when shops grow?

**Why:** a new shop is fast with any code. The real question is a shop with a year or more of bills. The laptop keeps one such shop for good, **Big Load Mandi** (`bigshop.deskanion.localhost`), so every change to a report, list or search can be timed on it before it reaches a real shop.

## 1. What is in it

Made in the laptop's admin panel like any client shop (Clients → bigshop → Create shop), then filled by `deploy/seed-big-shop.py`: **365 days** of a busy mandi, every record made through the real Mandi screens' functions as the shop's own users (Owner, Big Cashier, Big Stock Keeper, Big Accountant, Big Rate Manager), with the clock moved back day by day:

| Every day | How many |
|---|---|
| Today's rates (05:00) | all 30 items |
| Goods arrivals, approved by the Owner (05:30) | about 3 trucks, enough for the day |
| Counter bills, Cash or UPI (07:00–19:00) | 80 |
| Khata bills (07:00–19:00) | 60, from 300 customers |
| Payments taken (19:10) | up to 25 |

A year ≈ 51,000 bills, about 9,000 payments, a few hundred thousand ledger rows. These numbers are our estimate of a busy shop, not measured from a real one. All names are made up.

## 2. Commands

```bash
cd ~/Documents/Projects/erp/erp-platform
bash deploy/dev.sh seed-big                 # fill or continue (about 1 minute per shop day; a year ≈ 6–7 hours)
bash deploy/dev.sh speed-check              # time the everyday screens (read-only, about 2 minutes)
bash deploy/dev.sh test bigshop.deskanion.localhost erp_mandi --module erp_mandi.tests.test_stock_sum
```

`seed-big` is safe to stop (Ctrl+C) and run again: each finished day is remembered and every record has a fixed ID, so nothing is made twice. It pauses the shop's scheduler while it runs and switches it back on at the end. `seed-big bigshop.deskanion.localhost 730` would go back two years.

## 3. Reading the speed check

It prints the table sizes, which of our database indexes the shop has (`erp_mandi/indexes.py`), then each screen's best time of three, for example:

```
Khata book open                               0.412s
Customer box, nothing typed                   0.180s
Statement 1 year (Sharma Hotel 1)             0.095s
```

Then which index MariaDB picks for the queries that grow with the shop, and a check that the stock report's database sum equals the old way of adding every movement (12 dates, must say `12/12`).

**What is fast enough:** under 1 second for a screen the shop opens many times a day; under 3 seconds for a report of a year. Slower: tell Claude Code which line, before it reaches real shops.

## 4. The rule it checks

Each shop is its own database with one company, so filtering by company narrows nothing. A query that grows with the shop must start from something that picks few rows (a customer, a date, an item) and have an index on it. Our indexes live in `erp_mandi/indexes.py` and are made on **every** migrate, never by a patch: Frappe marks all patches as done on a new shop without running them, so a patch index never reaches shops made later (found 2026-12-15: the absent-customer index was missing on every panel-made shop). Engineering rules §2.

## 5. Results so far

**15-12-2026**, bigshop with one year: 50,823 bills, 343,839 ledger lines, 148,320 stock lines, 9,115 payments, 300 customers. Best of 3, as the Owner, on the laptop.

| Screen | Before the indexes | After (`migrate`) |
|---|---|---|
| Shop menu (today) | 1.18 s | 0.33 s |
| Khata book open | 0.88 s | 0.09 s |
| Customer box, nothing typed | 0.76 s | 0.03 s |
| Absent customers | 0.60 s | 0.12 s |
| Returns: find customers | 0.32 s | 0.04 s |
| Opening khata open | 0.99 s | 0.14 s |
| Who owes money (today) | 0.51 s | 0.10 s |
| Daily sales (1 year) | 0.54 s | 0.63 s (a full year; fine) |
| Stock 6 months ago | 0.31 s | 0.32 s |

Everything else was under 0.3 s both times. Stock report (database sum) matched the old replay on 12 of 12 dates. Next time: run `speed-check` again after big changes and add a dated row here when a screen goes over about 0.5 s.
