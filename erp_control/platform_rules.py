"""The platform's agreed rules in one place, for the panel's "Rules" page (user request 2026-11-30).

Plain words: each rule says what, why and an example, and where it is written down (ADR or doc).
Numbers that live in Control Settings are filled in from there, so the page never disagrees with
what the panel really does. Add a rule here whenever the user decides one (and in its source doc).
"""

import frappe

from erp_control import rules

# {trial_days}, {grace_days}, {reminders} and {domain} are filled from Control Settings / rules.py.
RULES = [
    {"area": "Making shops", "rules": [
        {"rule": "Shops are made only here, in the admin panel.",
         "why": "One way to make a shop means every shop is set up the same and every step is logged.",
         "example": "Clients → new client → Create shop. The server command new-shop is only for emergencies.",
         "source": "ADR-053 note, DEPLOYMENT-GUIDE part P"},
        {"rule": "Create shop needs the owner's real email.",
         "why": "The owner's first password is set through a link sent to that email.",
         "example": "ramesh@gmail.com is fine; an address ending in .invalid is refused.",
         "source": "ADR-057, T-073"},
        {"rule": "A new shop gets only the Owner. The Owner adds staff in the shop (Staff screen).",
         "why": "The owner decides who works in the shop; we never make logins nobody asked for.",
         "example": "Sharma Mandi starts with one sign-in: the owner's email.",
         "source": "ADR-057, T-073"},
        {"rule": "Short code: made from the shop name; can be changed until Create shop, then locked.",
         "why": "It is part of the shop's account names, which cannot be renamed later.",
         "example": "Sharma Mandi → SM; if SM is taken → SM2. Accounts become Cash - SM.",
         "source": "T-076, DEPLOYMENT-LOG Q-21"},
        {"rule": "Shop address: NAME.{domain}; on staging stg-NAME.{domain}.",
         "why": "Staging can never take a real shop's address.",
         "example": "sharma.{domain} on production, stg-sharma.{domain} on staging.",
         "source": "T-070 step 7a"},
        {"rule": "A shop is never deleted from the panel. Close it instead.",
         "why": "Deleting loses bills and khata that the trader may still need.",
         "example": "Set status to closed; its data stays.",
         "source": "Tenant rules (T-070)"},
    ]},
    {"area": "Sign-in and staff", "rules": [
        {"rule": "No password is ever sent by email. The owner gets a set-password link that works once, for 3 days.",
         "why": "Email can be read by others; a link that expires is safer.",
         "example": "Welcome mail: shop address, sign-in email, Set your password link.",
         "source": "ADR-057"},
        {"rule": "If the link is lost: Send set-password link again, or Make new Owner password (shown once, then forgotten, logged).",
         "why": "The panel keeps no shop passwords.",
         "example": "Client page → Owner sign-in → Show new Owner password (once).",
         "source": "ADR-057, T-073"},
        {"rule": "Staff roles are fixed: Cashier, Stock keeper, Accountant, Rate manager. Owner and admin roles can never be given.",
         "why": "A staff member must never get the owner's or the system's powers.",
         "example": "A cashier can bill but cannot open the Staff screen.",
         "source": "ADR-057, RBAC.md"},
        {"rule": "Staff without email get a made-up sign-in: ROLE.SHOP@{domain}. The middle part is the shop's own address name.",
         "why": "Every person signs in as themselves; the made-up address never needs a mailbox.",
         "example": "Shop ramesh.{domain} → cashier.ramesh@{domain}; a second cashier → cashier2.ramesh@{domain}.",
         "source": "ADR-057, DEPLOYMENT-LOG"},
        {"rule": "Mail to made-up sign-ins is dropped (Cloudflare Email Routing catch-all = Drop).",
         "why": "No bounces that could hurt our email reputation.",
         "example": "Cloudflare → Email → Routing rules → Catch-all → Drop, enabled.",
         "source": "DEPLOYMENT-GUIDE part H"},
        {"rule": "Someone who leaves is switched off, never deleted.",
         "why": "Their bills and history stay correct; they are signed out at once.",
         "example": "Staff screen → Switch off.",
         "source": "ADR-057"},
        {"rule": "Shop two-step sign-in is off by default; once on, a mail problem never switches it off.",
         "why": "Owners choose it; security that silently turns off is worse than none.",
         "example": "Client page → two-step on for that shop.",
         "source": "ADR-056, ADR-046"},
    ]},
    {"area": "Trials, payments and pausing", "rules": [
        {"rule": "Free trial: {trial_days} days. Then {grace_days} days of grace, then the shop is paused.",
         "why": "Time to pay without losing work.",
         "example": "Reminders {reminders} days before the end (email if the owner has one, else a note to call).",
         "source": "T-070 step 5, Control Settings"},
        {"rule": "A recorded payment moves 'paid until' and lifts a pause that was for non-payment.",
         "why": "Paying again must reopen the shop with everything.",
         "example": "Record payment → the shop opens on the next Apply.",
         "source": "T-070 step 5"},
        {"rule": "Plans: Business ₹299/month (Owner + 3 staff), Pro ₹499/month (Owner + 10 staff), both unlimited bills and every feature, each with a one-time setup charge of ₹2,500; plus the free trial.",
         "why": "Decided by you 2026-11-29 (prices; Business changed to ₹299 on 2026-11-30) and 2026-11-30 (staff limits).",
         "example": "First payment on Business for 1 month: ₹2,500 + ₹299 = ₹2,799; then ₹299 a month. Normal Business price: first year ₹6,088, each later year ₹3,588.",
         "source": "T-077, DEPLOYMENT-LOG Q-19, ADR-023"},
        {"rule": "Recording a payment fills in what the plan asks for; the setup charge is asked only once per shop. Change the shop's plan (e.g. Free trial → Business) before recording its first payment.",
         "why": "Fewer typing mistakes; a different amount is still saved as received, with a warning.",
         "example": "Client → plan Business → Payments → new: Due ₹2,799 (setup ₹2,500 included).",
         "source": "T-077"},
        {"rule": "A special price for one shop is set on the client's page → Special price: choose the plan, type the final price for the first year (setup included) and for each later year; the discount % is worked out for you. Payments then follow it. Write why.",
         "why": "Deals with early customers without special code (ADR-023: configuration, never code per client). Every change is logged on the client.",
         "example": "First customer: ₹4,000 the first year instead of ₹6,088 (34.3% off), then ₹2,000 a year instead of ₹3,588 (44.3% off). Paying 12 months: ₹4,000; month by month: ₹333/334 adding up to ₹4,000.",
         "source": "T-077, user decision 2026-11-30"},
        {"rule": "Plan limits are checked in the shop: a sign-in over the limit cannot be added or switched on; the Owner counts as one.",
         "why": "The plan price matches what the shop uses.",
         "example": "Business: the 4th staff member is refused with 'Your plan allows 4 sign-ins, the Owner included'.",
         "source": "T-077, erp_core tenant.py"},
    ]},
    {"area": "Data and privacy", "rules": [
        {"rule": "We never delete a shop's data on our own. A trial that ends or a missed payment only pauses the shop.",
         "why": "Decided 2026-11-30: the trader can always come back with everything.",
         "example": "A shop paused for six months still has all its bills.",
         "source": "DEPLOYMENT-LOG Q-18"},
        {"rule": "If a shop asks, its data is deleted within 30 days. Offer them a download (export) first.",
         "why": "Privacy law (DPDP Act 2023); traders must keep their own books about 6 years (GST).",
         "example": "Owner emails support → we send the export → we delete.",
         "source": "Privacy notice, DEPLOYMENT-LOG Q-18"},
        {"rule": "Backups are encrypted: nightly kept 35 days, monthly about one year. Servers in India (Oracle, Mumbai); one database per shop.",
         "why": "A lost server can be rebuilt; one shop can never see another's data.",
         "example": "Deleted data disappears from backups as they expire.",
         "source": "DEPLOYMENT-GUIDE parts K/K2"},
        {"rule": "Privacy notice is public at /privacy on this admin site.",
         "why": "Required before paid customers; a lawyer reads it once.",
         "example": "admin.{domain}/privacy (Cloudflare Access must let the path privacy through).",
         "source": "T-079"},
        {"rule": "Only made-up (synthetic) data in development and tests; secrets never in code, logs or docs.",
         "why": "Real customer data must never leave production.",
         "example": "Test shops use names like t073new.localhost and @example.invalid emails.",
         "source": "AGENTS.md §6"},
    ]},
    {"area": "Our name, Frappe and ERPNext", "rules": [
        {"rule": "Shop pages show the shop's own name and logo, never Frappe or ERPNext.",
         "why": "White-label product; their trademarks may not be used as our identity.",
         "example": "Sign-in page, loading screen and browser tab show Sharma Mandi and a shop icon.",
         "source": "T-076, ADR-023, COMPLIANCE_TRACKER"},
        {"rule": "Copyright and licence notices are never removed: shop staff reach them by Shop menu → Open-source licences.",
         "why": "Frappe (MIT) and ERPNext (GPL v3) licences require their notices to stay.",
         "example": "/licences lists Frappe Framework and ERPNext with copyright, licence and source links.",
         "source": "COMPLIANCE_TRACKER, audit 2026-11-30"},
        {"rule": "Never change Frappe or ERPNext code; all changes live in our apps (erp_core, erp_mandi, erp_control).",
         "why": "Upgrades stay possible and safe.",
         "example": "Hiding a menu is a setting in Screen Hide Settings, not an edit of Frappe.",
         "source": "AGENTS.md §4"},
        {"rule": "Never give a customer System Manager or Administrator rights.",
         "why": "Those roles can change the whole site, including other people's access.",
         "example": "The shop owner has the Mandi Owner role only.",
         "source": "AGENTS.md §4, RBAC.md"},
    ]},
    {"area": "Prices and bills", "rules": [
        {"rule": "A bill uses only today's price from Today's rates; the screen never guesses a price.",
         "why": "Mandi prices change every day.",
         "example": "Tomato ₹20 today, ₹28 tomorrow. No price today → 'No price today for Tomato'.",
         "source": "DEPLOYMENT-LOG D-35"},
        {"rule": "Only the Owner or Rate manager sets prices (Today's rates, or Set price on New bill). Every change is in Who did what.",
         "why": "Prices decide the money; changes must be traceable.",
         "example": "Who did what: 'Tomato: 20 to 28 per Kg, from 10:05'.",
         "source": "T-062, T-076"},
        {"rule": "Saved bills are never edited or deleted; mistakes are corrected with a return or cancel that points to the original.",
         "why": "Accounts must show the full history.",
         "example": "Wrong bill → Return goods, not delete.",
         "source": "DOMAIN_RULES_LEDGER, AGENTS.md §7"},
        {"rule": "The bill heading (address, phone, email, GSTIN, logo, last line) is set by the Owner in Shop settings. The shop name on bills is the company name.",
         "why": "Bills must look like the shop's own; only the Owner decides what they say. Every change is in Who did what.",
         "example": "Shop settings → Bill heading → Save. Printing a GSTIN does not make the bill a GST tax invoice.",
         "source": "T-075"},
        {"rule": "Anyone who may print a bill may email it as a PDF: at most 30 per person per hour, never from a restored copy of a shop.",
         "why": "Customers get a clean bill; mail cannot be misused for spam; a restored copy never mails real customers.",
         "example": "Counter → Email bill. The mail shows the shop's name and comes from our support address; replies go to the bill heading email.",
         "source": "T-075"},
        {"rule": "Traders get bills as PDF, never as CSV.",
         "why": "A CSV file is not readable for a trader or customer.",
         "example": "Bill page → Download PDF. The item table has no Download/Upload buttons.",
         "source": "T-075, DEPLOYMENT-LOG Q-22"},
    ]},
    {"area": "Changing the software", "rules": [
        {"rule": "Code is committed only when you say commit, after an audit of the changes and after you test.",
         "why": "Nothing unchecked reaches the servers.",
         "example": "Finish → audit → you test on dev → you say commit → release (guide part J).",
         "source": "AGENTS.md §6, user decision 2026-11-30"},
        {"rule": "Every release goes to staging first, then production.",
         "why": "Problems are found where no customer works.",
         "example": "DEPLOYMENT-GUIDE part J.",
         "source": "DEPLOYMENT-GUIDE"},
    ]},
]


def values():
    s = frappe.get_cached_doc("Control Settings")
    return {"trial_days": int(s.trial_days or 30), "grace_days": int(s.grace_days or 0),
            "reminders": "/".join(str(d) for d in rules.REMINDER_DAYS), "domain": s.domain or "DOMAIN"}


def filled(text, v):
    for key, value in v.items():
        text = text.replace("{" + key + "}", str(value))
    return text


@frappe.whitelist()
def get_rules():
    frappe.only_for("System Manager")
    v = values()
    return [{"area": section["area"],
             "rules": [{k: filled(r[k], v) for k in ("rule", "why", "example", "source")} for r in section["rules"]]}
            for section in RULES]
