# Stock checker – setup from your phone (about 10 minutes)5

This checks the Springfield SAINT 9mm 32rd mag (ARS6032) every ~5 minutes at
Springfield, GritrSports, Sportsman's Warehouse, EuroOptic and Palmetto State
Armory, on GitHub's servers (free), and sends a loud alert to your phone naming
the store that has it in stock. Tapping the alert opens that store's page.

Each run's log (Actions tab → latest run → check) lists every store as
`in`, `out`, `unknown` or `error`. A store showing `unknown` or `error` every
time means that store's page couldn't be read and needs a fix. The store list
is at the top of `check_stock.py`.

## 1. Get the alert app
1. Install **ntfy** from the Play Store.
2. Tap **+**, and subscribe to a topic name only you would guess, e.g.
   `mags-7x92kq-yourname`. (Anyone who knows the name can see your alerts,
   so make it random.)

## 2. Make the GitHub repo
1. Sign up / sign in at github.com in your phone's browser.
2. Create a **new public repository** (public = unlimited free run time;
   nothing private is stored in the code).
3. Add three files using **Add file → Create new file**, pasting each one:
   - `check_stock.py`
   - `.github/workflows/stock-check.yml` (type the full path, slashes included)
   - `README.md` (optional)

## 3. Add your topic as a secret
Repo **Settings → Secrets and variables → Actions → New repository secret**
- Name: `NTFY_TOPIC`
- Value: your topic name from step 1

## 4. Test it
**Actions** tab → **Stock check** → **Run workflow** → tick
"Send a test alert" → Run. Your phone should buzz within a minute.

## Notes
- While it's in stock you'll get an alert every ~5 minutes. Once you've
  ordered, go to **Actions → Stock check → ⋯ → Disable workflow**.
- If a run fails (page blocked or layout changed), GitHub emails you.
- GitHub pauses scheduled runs if a repo has no activity for 60 days.
- To watch a different product, add a repo **variable** `PRODUCT_URL` and
  add `PRODUCT_URL: ${{ vars.PRODUCT_URL }}` under `env:` in the workflow.
