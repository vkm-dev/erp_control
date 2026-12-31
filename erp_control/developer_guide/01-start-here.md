<!-- changed: 2026-12-31 · part: Start -->
# Start here: I want to…

Every step for running Deskanion ERP is in this guide, one chapter per job, with the commands, what you should see, and examples. Use **Find in the guide** (top) to search all chapters, e.g. `restore`, `new shop`, `Cloudflare`. **Print or save as PDF** prints the open chapter.

| I want to… | Chapter |
|---|---|
| See that last night's backup ran | Check backups and practise a restore, part 2 |
| Practise opening a production backup (staging or my Mac) | Check backups and practise a restore, parts 3–4 |
| Get one shop's data back from yesterday | K. Backups, restore, rollback (table "Situation → Command") |
| Bring a lost server back | K. … "The keep-safe kit, and getting a lost server back in about an hour" |
| Copy backups to Google Drive too | K. … "Second copy on Google Drive" |
| Put a new version live (staging, then production) | J. Every new version |
| Undo a bad release | K. … `erp.sh rollback` |
| Make a new client shop | P. The admin panel |
| Set up a server from nothing | Deployment: start here, then A–D, E–F, G–I |
| Know if a server is unwell | L–O. Watching the servers |
| Start the laptop, see a code change, fix a laptop problem | Laptop: daily commands |
| Show the product to a client | Showing the product to a new client |
| Check that screens stay fast as shops grow | Load-test shop |
| Rehearse the panel and a release on the Mac | Mac rehearsal |
| Change the website deskanion.com, put it live, see enquiries | Q. The website |

## Where this guide lives, and how it stays right

- Each chapter is one file in `frappe-bench/apps/erp_control/erp_control/developer_guide/` (the admin app), so a release brings the guide that matches the code it runs. The laptop shows the newest; the live panel shows the deployed version.
- **Rule (2026-12-15):** any change to a step, command or screen updates its chapter in the same task, and the chapter's "Last changed" date. Claude Code does this as part of each task.
- It never holds passwords, keys or tokens. Those stay in `.private/` on the Mac, `secrets/` on the servers, and your password manager.
- Chapters starting with **Old:** are earlier checklists kept as they were written, for reference.

Shops have their own guide: in each shop, side menu → **Help** (one chapter per screen, each role sees its own).

## The words used here

| Word | Means |
|---|---|
| **dev**, laptop | your Mac running everything in Docker (`deploy/dev.sh`) |
| **staging** | the practice server: every release goes there first |
| **production** | the live server with real shops |
| **site**, shop | one client's own database and address, e.g. `sharma-jaipur.deskanion.com` |
| **release**, tag | a fixed version of the code, e.g. `2026.12.15-1` |
| **bucket** | Oracle's file store where locked backups are kept |
| `erp.sh` | the server tool (`deploy/server/erp.sh`): deploy, backup, restore, check |
