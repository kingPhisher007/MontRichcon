# Mont Richcon Block Factory system

Django app for orders, deliveries, production, procurement, expenses, receipts and reports.
Requirements: `docs/REQUIREMENTS.md`. Progress: `status.md`. Working rules for AI helpers: `AGENTS.md`.

## Run it locally (Fedora)
```bash
cd ~/Projects/montrichcon
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # local settings; .env is git-ignored
python manage.py migrate
python manage.py createsuperuser    # this is the admin
python manage.py seed_demo          # optional: demo users clerk1 and driver1 (prints their passwords)
python manage.py runserver
```
Open http://127.0.0.1:8000/ and log in as the admin.

## Run the tests
```bash
python manage.py test
```
All tests must pass before anything is deployed or committed as finished.

## What exists (Sprints 1 to 6)
- Login and logout, users created by the admin only.
- Permissions chosen per user (module and action), role templates as a starting point.
- Receipts permissions can carry a use count that counts down to zero; everything else is permanent until revoked.
- Append-only audit log (logins, failed logins, user and permission changes, every limited-use permission used).
- Settings (curing days, delivery payout rate, receipt prefix, company name) editable by the admin only.
- Plugin switch (all plugins off until the admin turns them on).
- Lists (Sprint 2): products, customers (with delivery destinations), suppliers, machines, vehicles, drivers, expense categories. Add, edit, deactivate; every change audited.
- Purchases (cement, quarry dust) and daily expenses with filters, CSV export and void-with-reason (Sprint 3).
- Production per machine, downtime with reasons, and a stock ledger with curing (Sprint 4).
- Orders (paid in full, in part or not yet), sales (sold and delivered the same day), payments, and a Deliveries tab that takes blocks out of stock (Sprint 5, 5.1).
- Numbered receipts and delivery notes (original, then DUPLICATE), an order timeline, the daily summary, labour pay and 11 reports with CSV download (Sprint 6).
- Raw materials (cement by brand and grade in bags; quarry dust counted when bought) under Inventory (Sprint 5.1).
- Light and dark mode (follows your system; toggle in the sidebar) and infographics on the home page.

## Notes
- No internet needed in the browser: styles, icons and charts are all local.
- After pulling Sprint 2, 3, 4, 5 or 6 run `python manage.py migrate` (it seeds the blocks, machines and expense categories). Then enter the selling prices under Products.
- The default database is SQLite. Row locking and PostgreSQL behaviour are not tested until we run on PostgreSQL.
- The old PHP version in `~/Projects/construction-ms` is reference only and is not used.

## First steps after install
1. `python manage.py migrate` and `python manage.py createsuperuser`.
2. Products: enter the five block selling prices.
3. Stock > Opening balance: enter cement, quarry dust and any blocks already on site.
4. Then record purchases, production and expenses.
5. When a customer orders: Home > New order, then Deliveries > Record delivery when the blocks leave.
6. For local development set `export DJANGO_DEBUG=1` in the terminal first (or set `DJANGO_SECRET_KEY`, see `.env.example`).

## Hosting on Render (Postgres)
- The app reads `DATABASE_URL` (Postgres). Without it, it uses local SQLite as before, so nothing changes on your own machine. Locally run `pip install -r requirements.txt` once after pulling this version.
- `render.yaml` describes the web service and database; `build.sh` installs, collects static files, migrates and creates the first admin from `DJANGO_ADMIN_USERNAME` and `DJANGO_ADMIN_PASSWORD`.
- Free plans are for demos only: the free database is deleted 30 days after creation and the free web service sleeps after 15 minutes. For real records use paid plans.
- Set `DJANGO_ADMIN_PASSWORD` as a secret in the Render dashboard. Never commit it.
