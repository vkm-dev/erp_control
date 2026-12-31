<!-- changed: 2026-12-31 · part: Website -->
# Q. The website (deskanion.com)

`deskanion.com` is the company website: it shows Deskanion's software (mandi first, more later) and brings in enquiries. It is **separate from the ERP**: its own folder, its own Git repo, hosted free on Cloudflare Pages (not on the Oracle servers). A website problem never touches the shops, and a server problem never takes the website down.

## Q1. Where everything is

| What | Where |
|---|---|
| Files on the Mac | `~/Documents/Projects/erp/website/` (not inside erp-platform or the apps) |
| Git | own repo, private on GitHub: `vkm-dev/deskanion-website`, branch `main` |
| Hosting | Cloudflare → **Workers & Pages → deskanion-site** (free plan, same account as the ERP DNS) |
| Addresses | `https://deskanion.com` (home), `https://deskanion.com/mandi/` (mandi page); `www.deskanion.com` too |
| Test address | `https://deskanion-site.pages.dev` (always the newest deploy) |
| Enquiry form | `functions/api/enquiry.js` → email to `support@deskanion.com` through Brevo, copy kept in Cloudflare KV |
| Links into the panel | Privacy → `admin.deskanion.com/privacy` (public). Free trial buttons go to the enquiry form, not the panel (Q7) |

Files in the folder:

| File | Holds |
|---|---|
| `index.html` | home page: Deskanion as a whole, product cards, why, safety, steps, price, form |
| `mandi/index.html` | mandi software page: sample bill, 12 features, price, form |
| `site.js` | **the lists to edit**: `SITE` (contact numbers), `PRODUCTS`, `FEATURES`, `WHY`, `FACTS`; language switch; the form |
| `site.css` | the look (Deskanion brand colours, light only) |
| `functions/api/enquiry.js` | the form handler that runs on Cloudflare |
| `_headers`, `robots.txt`, `sitemap.xml` | security headers, search-engine files (add a new page to `sitemap.xml`) |
| `.gitignore` | keeps `.wrangler/` (Cloudflare login cache) out of Git |

Every text is written twice, Hindi and English, side by side (`<span class="hi">…</span><span class="en">…</span>`, or `hi`/`en` fields in `site.js`). **English is the default**; the **हिंदी / English** button switches and is remembered on that device. Change both languages together.

## Q2. Change the site (the routine)

1. Edit the files in `website/` (or ask Claude Code to).
2. Look at it on the Mac: `cd ~/Documents/Projects/erp/website && python3 -m http.server 8765`, open `http://localhost:8765`, check Hindi and English, phone width too. The form shows "Could not send" here: normal, it runs only on Cloudflare. Stop the server with Ctrl+C.
3. Save the history:
   ```
   cd ~/Documents/Projects/erp/website
   git add -A && git commit -m "what changed"
   git push
   ```
4. Put it live:
   ```
   cd ~/Documents/Projects/erp/website && npx wrangler pages deploy . --project-name deskanion-site --branch main
   ```
   You should see **Compiled Worker successfully**, **Uploading Functions bundle**, then **Deployment complete!**
5. Open `https://deskanion.com`, press **Cmd+Shift+R** (skip the old copy) and check the change.

**Run the deploy from inside `website/`** with `.` as shown. Run from `erp/` as `deploy website`, Wrangler does not find `functions/`: the pages go live but the form stops working (`/api/enquiry` returns the home page).

Push and deploy are separate: `git push` only saves to GitHub; only `wrangler pages deploy` changes the live site.

If Wrangler says you are not logged in: `npx wrangler login` → browser → the Cloudflare account that has deskanion.com → **Allow**.

## Q3. Common changes

| I want to… | Do this |
|---|---|
| Show the WhatsApp button and numbers | `site.js` → `SITE`: `whatsapp: "91XXXXXXXXXX"`, `phone`, `email` (digits with 91, no +). Empty = hidden. Use a Deskanion WhatsApp Business number, not another business's |
| Add a product that is coming | `site.js` → `PRODUCTS`: new entry with `status: "soon"`. It appears as a card and in the form's software list |
| Launch a product with its own page | copy `mandi/` to e.g. `school/`, change its texts; `PRODUCTS` entry `status: "now"`, `href: "school/index.html"`; add its id to `PRODUCTS` in `functions/api/enquiry.js` (else its enquiries say "other"); add the page to `sitemap.xml`; footer link in both pages |
| Change a feature or the safety facts | `site.js` → `FEATURES` (mandi page), `WHY` / `FACTS` (cards) |
| Change the default language | `site.js` → `setLang(saved === "hi" ? "hi" : "en")` and `<html lang="en" data-lang="en">` in each page |

Claims on the site must be true of the live product (features from the shop Help guide, safety facts from the privacy notice). No made-up customers, reviews or numbers; sample figures carry "Sample, for illustration".

## Q4. The enquiry form

What happens: visitor sends name, mobile, software, city, business, message → `/api/enquiry` checks it (name, 10-digit Indian mobile; a hidden field catches bots, who get a silent "ok") → saves a copy in KV `LEADS` → emails `support@deskanion.com` with subject **New enquiry (Mandi software): name, city**. The visitor sees the red "Could not send" only if **both** the email and the KV copy failed.

Settings, in Cloudflare → **deskanion-site → Settings**:

| Name | Kind | Value |
|---|---|---|
| `BREVO_API_KEY` | Secret | Brevo API key **deskanion-website** (Brevo → SMTP & API → **API keys & MCP**; restricted, only Transactional email = All) |
| `LEAD_TO_EMAIL` | Text | `support@deskanion.com` |
| `LEAD_FROM_EMAIL` | Text | `support@deskanion.com` (the verified Brevo sender) |
| `LEADS` | Binding, KV namespace | `deskanion-leads` (Storage & databases → Workers KV) |
| `TURNSTILE_SECRET` | Secret, optional | only if spam starts: also set `SITE.turnstileKey` in `site.js` |

A changed setting works only after the next deploy (Q2 step 4).

This API key is **not** the ERP's SMTP key `deskanion-erp` (Brevo → SMTP tab). Never change or delete that one for the website. Leave Brevo's "block unauthorized IPs for SMTP keys" off unless the ERP server IPs are listed first.

**Test after any form change:** send the form on `https://deskanion.com` with your own number and message "test" → green "Thank you" → the email arrives within a minute or two (check spam).

**See every enquiry, also ones whose email failed:** Cloudflare → Storage & databases → Workers KV → `deskanion-leads` → **KV Pairs**. Each key is `lead:<time>:<mobile>`.

## Q5. DNS (already done; for checking or redoing)

The website uses only `deskanion.com` and `www.deskanion.com`, added under **deskanion-site → Custom domains** (Cloudflare made the records). Everything else in DNS belongs to the ERP and email: `*` → production, `stg-*` → staging, `brevo1`/`brevo2`/`img`/`r` and the TXT records → Brevo, the locked MX records → Cloudflare Email Routing. Never change those for the website. `www` has its own record, which wins over `*`; shops are not affected.

## Q6. When something is wrong

| You see | Why, and what to do |
|---|---|
| Form says "Could not send", no email | KV or Brevo failed: check the 3 variables and the `LEADS` binding (Q4), then deploy again. Brevo key expired (Q8)? make a new one, paste it into `BREVO_API_KEY`, deploy |
| Green "Thank you" but no email | look in spam; Brevo → Transactional → Logs; the enquiry is still in KV (Q4) |
| `/api/enquiry` returns the home page | deployed from the wrong folder (Q2): deploy again from inside `website/` |
| Old page still shows | Cmd+Shift+R; the deploy output must say "Deployment complete" |
| A link asks for a Cloudflare login | it points into `admin.deskanion.com` behind Cloudflare Access: only `/privacy` is public (Q7) |
| deskanion.com does not open | Cloudflare → deskanion-site → Custom domains: both must say **Active** |
| Shops stopped opening after a DNS change | undo it: only the two website records belong to the website (Q5) |

## Q7. Open points

- **Free trial buttons** (mandi page top, both footers) go to the enquiry form (`#contact`) since 2026-12-31: you make the trial shop yourself in the panel. `admin.deskanion.com/start` stays behind Cloudflare Access while self sign-up is off. When you turn self sign-up on: open the `start` Bypass paths (P. The admin panel, second app), check `https://admin.deskanion.com/start` opens in a private window, then point those three buttons back to it.
- **WhatsApp:** empty until there is a Deskanion WhatsApp Business number (Q3).
- **Google:** optionally add `deskanion.com` to Google Search Console and submit `https://deskanion.com/sitemap.xml`.
- **Privacy at `deskanion.com/privacy`:** optional redirect to `admin.deskanion.com/privacy` (open decision 7).

## Q8. Keep in mind

- The Brevo API key **expires after 90 days without use**: with no enquiries for 3 months it stops working (the KV copy still keeps every enquiry). Send a test enquiry now and then.
- No secrets in the website folder or Git: the Brevo key lives only in Cloudflare. `.wrangler/` holds your Cloudflare login cache and stays out of Git (`.gitignore`).
- Free plan limits are far above a sales site's needs (Pages bandwidth unlimited, 100,000 form requests a day, KV 1,000 writes a day).
