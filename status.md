# status.md: Mont Richcon Block Factory system

Last updated: 2026-12-03 (Sprint 6 done)

## Where we are
**Sprints 1 to 6 (with 5.1) are done and tested** (288 tests pass). dr_doak has the app running on his Fedora (Python 3.15, Django 5.2.19; Sprint 1 to 4 screens load). He found it complex and could not record orders, because orders did not exist yet: that is what Sprint 5 adds.
- Sprint 1: skeleton, login, users, permissions, limited-use receipt permissions, audit log, settings, plugin switch.
- Sprint 2: masters (products, machines, customers with delivery destinations, suppliers, vehicles, drivers, expense categories), all permission-checked and audited, seeded. Whole UI redone in plain CSS: modern look, light and dark mode, SVG infographics, no Bootstrap, no CDN.
- Sprint 3: purchases (cement bags, quarry dust trips) and daily expenses, with filters, CSV export, void-with-reason, price history and spend charts.
- Sprint 4: production per machine, downtime, stock ledger with curing, machine board, stock screens.
- Sprint 5 (2026-12-01): orders, payments and deliveries, built from dr_doak's answers (see below), plus a simpler menu.
- Sprint 6 (2026-12-03): receipts, delivery notes, order timeline, daily summary, labour pay, 11 reports, Today tiles (see below).
Next: **plugin work** (spreadsheet import needs the workbook; notifications; payroll; quotes/invoices), then the public website, then polish and hosting. dr_doak should test Sprints 5.1 and 6 first.

## Decisions made (details in docs/DECISIONS.md)
- Full rewrite in Python/Django. The old PHP app is reference only.
- Own permission system (not Django's built-in groups) so counts, admin-only codes and an audit trail work.
- Permissions are permanent until revoked, except receipts (`receipts.issue`, `receipts.reprint`), which can have a use count.
- Stock reduces only when a delivery is completed. Blocks cure 2 days (setting) before sale or delivery, same for all products.
- Delivery payout = blocks loaded x admin-only rate (0.40 now), paid to the whole loader team including the driver.
- Pay before delivery; credit only when someone with `orders.approve_credit` approves it.
- Delivery is free; for far deliveries the price per block is raised (no separate delivery fee), needs `orders.change_price`.
- Quarry dust is bought in trips with a price per trip; cement in bags.
- 3 machines, production recorded per machine per day, with explicit "did not work" days and reasons.
- Yield = blocks / cement bags; the full formula and the production pay rule come later.

## Build order (from docs/REQUIREMENTS.md section 8)
1. DONE Skeleton, users, permissions, audit
2. DONE Products, machines, customers, suppliers, vehicles/drivers, expense categories (+ new UI)
3. DONE Procurement and expenses
4. DONE Production per machine, downtime, stock ledger
5. DONE Orders with lines, payments, deliveries (stock moves when a delivery is recorded)
6. DONE Receipts (printable, numbered, limited-use permission), delivery notes, order timeline
7. DONE Daily summary, labour pay, dashboard tiles, reports
8. Plugin switch work: spreadsheet import (needs the workbook), notifications, payroll, quotes/invoices
9. Public website and WhatsApp order button
10. Polish, README, backups, hosting

## Open questions
- Production pay rule (so much per block, per bag, per machine crew?). Can wait.
- Is the delivery payout paid if the delivery fails? (assumed: yes, once loaded; confirm)
- Does the receipts countdown apply to issuing, reprinting, or both? (built: both are limitable; only the ones the admin gives a count are limited)
- Credit sales: limit per customer? usual due date?
- The old workbook (many sheets, names and phone numbers removed) is needed before the spreadsheet import.
- Website: logo, business phone/WhatsApp number, address, photos.

## Known gaps (not bugs, just not done)
- SQLite only so far; row locking is untested until PostgreSQL.
- No login throttling, no 2FA, no second-admin screen (use `createsuperuser`).
- Tested on Python 3.13 with Django 5.2; not yet confirmed on dr_doak's Fedora Python version.
- Seeded block prices are empty on purpose: dr_doak enters the real selling prices (Products screen).
- Infographics are server-drawn SVG/CSS; stock, output and money charts arrive with their sprints (3 to 7).
- Theme choice is remembered per browser only (localStorage); no per-user saved theme yet.
- Cement/quarry dust are Products of kind raw; their buying prices belong to Procurement (Sprint 3), not the product.

## How to run
See README.md. Tests: `python manage.py test`.

## Sprint 2: what was built
- App `apps/masters`: models, `registry.py` (one entry per list drives URLs, sidebar, permissions), `services.py` (create/update/deactivate/destinations, all audited), generic views, forms, seed migration 0002 (5 blocks, cement, quarry dust, Machine 1-3, 8 expense categories incl. Electricity (prepaid)).
- Rules enforced: no hollow 4"; one product per size and type; raw materials have no size or price; names unique ignoring case; vehicle plate unique and upper-cased; nothing is deleted, only deactivated.
- Permissions added: `vehicles.*` (view/add/edit/delete) and `expenses.manage_categories`. Machines use `production.manage_machines`. The `*.delete` codes now mean deactivate/reactivate. Selling price is locked unless the user has `products.change_price`.
- UI: static/css/app.css (tokens, light + dark, follows the system, toggle in the sidebar), static/js (theme toggle, mobile menu), inline SVG icons (`ui` template tags). Infographics: block range matrix with price, price bars, machine tiles, 14-day audit activity chart, user permission meters, build-progress timeline.

## Sprint 3: what was built
- Apps `apps/procurement` (Purchase) and `apps/expenses` (Expense), both on the abstract `VoidableRecord` in core; shared rules in `apps/core/records.py` (visibility, void, CSV with formula-injection guard, chart geometry).
- Purchase: date, supplier, item (raw only), quantity (part trips allowed), price each, total (always recomputed on the server), received by, paid by (cash/mobile money/bank), reference, notes. Live total preview on the form.
- Expense: date, category, description, amount, paid by.
- Rules: no future dates, quantity/price/amount above zero, only active suppliers/items/categories offered for new records (an old record keeps a retired one), supplier/item/category cannot be deleted once used.
- Nothing is deleted: voiding needs a reason, keeps the row (struck through, still listed with Show void), drops it from totals, and a void record cannot be edited. Perms: `procurement.delete` and `expenses.delete` now mean void.
- Without `records.view_all` a user sees, edits and voids only the records they created (others return 404), and totals/charts count only theirs.
- `procurement.export` and `expenses.export` give CSV of the filtered list. Default date filter is the last 30 days.
- Infographics: purchase price history sparkline per item with change since last buy, spend by supplier, expense where-the-money-went bars, expenses per week for 8 weeks, Today/Week/Month tiles.
- Fixed on the way: a model date with a callable default made Django flag the date as changed on every save (false audit rows); the forms now switch that off, with tests.
- Purchases do not move stock yet. The stock ledger (Sprint 4) will add stock from purchases; until then raw-material stock does not exist, so the low-stock level on products is not used yet.
- Deferred: receipt photo on expenses (needs file storage; decide at hosting time), payment method on expenses, supplier payables (plugin).

## Sprint 4: what was built
- Apps `apps/stock` (StockMovement ledger) and `apps/production` (ProductionRecord, MachineDay). Product got a non-editable `role` (cement / quarry_dust) so renaming products is safe.
- Ledger: append-only rows (model and queryset refuse edit/delete), signed quantity, kind (opening, purchase, production, usage, correction, undo), link to the source record, `available_on` for curing. A change to a source record adds an "undo" row for the old movements, then new rows. Quantities are always summed, never typed. Product row is locked while posting (real on PostgreSQL, ignored by SQLite).
- Purchases (Sprint 3) now post to the ledger on create, on quantity/item/date change, and on void. Migration `stock.0002` back-fills existing purchases.
- Production record: date, machine, block, good, rejected, cement bags, dust trips (part trips ok), crew, notes. Good blocks go in (curing for the `curing_days` setting, default 2); cement and dust come out; rejects never enter stock. One live record per machine, day and block. Yield = good blocks / cement bags.
- Downtime: "Did not work" or "Worked, but lost time" (hours needed), with a reason (breakdown, no power, no materials, not enough workers, rain, maintenance, other). Production cannot be recorded on a not-working day and vice versa (void the other first). Void rather than delete.
- Machine board: 14 days x active machines: worked, worked with lost time, did not work, not entered (blank days stay visible).
- Stock screens: block cards (available vs curing, next ready date, low-stock warning on available), raw material cards, movement history with filters and links back to the source, opening balance / correction form (`stock.adjust`, reason required, audited).
- Negative stock is allowed but warned loudly (production recorded before purchases/opening balance are entered).
- Production data is shared: anyone with `production.view` sees all records (not own-only like money records). `production.delete` means void.
- Infographics: machine board, good blocks per day, output per machine, why machines stopped, stock cards, home "Blocks in stock".
- Not done: per-product curing (one setting for all, as decided), production pay rule, cement/dust reconciliation report (usage vs purchases), low-stock warnings on raw materials beyond the card flag.

## Sprint 5 plan (next)
Orders with lines (block, quantity, price, optional price change with `orders.change_price`), payments (cash, mobile money, bank), receipts (own number series, DUPLICATE on reprint, limited-use `receipts.*`), pay-before-delivery rule with credit approval (`orders.approve_credit`), order timeline. Orders reserve nothing; stock moves when a delivery completes (Sprint 6). Sellable quantity = available (not curing).

## Sprint 3 plan (done, kept for reference)
Procurement (cement in bags, quarry dust in trips, price per unit, supplier) and daily expenses (category, amount, who, receipt note), with list/add/edit, permissions, audit, tests, and spend infographics (by category, by week).

## Sprint 5: what was built (orders, payments, deliveries)
dr_doak's rules: payment is taken at the counter, then the order is recorded with name and delivery location; sometimes the customer has no money yet, so an order can be paid in full, in part, or not at all. Usually one block type per order, but a customer can order several types, and deliveries can be the same day or later, in one go or several trips. Deliveries are recorded in a separate Deliveries tab against the order. Products are only the blocks; cement and quarry dust are raw materials. He does not want Machines, Machine downtime, Vehicles or Drivers in the menu.
- App `apps/orders`: Order (+ OrderLine), Payment, Delivery (+ DeliveryLine). Order number ORD-0001. Order total, paid, balance, delivered and left are always worked out from the lines, non-void payments and non-void deliveries; nothing is typed in.
- New order screen: customer (existing optional, or just a name), phone, delivery location, one or more block rows (price filled from the product; only `orders.change_price` may change it), and an optional "paid now" amount with method and reference. Live order total.
- Payments: added from the order page in parts; cannot exceed the balance; voided with a reason (permission `orders.cancel`). Void payments stop counting.
- Deliveries tab: Record delivery -> pick an order with blocks left -> enter quantity per line (default: all that is left). Stock goes down at that moment (`StockMovement.DELIVERY`). Cannot deliver more than ordered; stock may go below zero with a warning. Delivering while money is owed needs `orders.approve_credit` (the admin always has it) and shows "Delivered on credit". Loader payout = blocks x `delivery_payout_rate` (setting), fixed on the delivery and shown only with `reports.view_costs`.
- Voiding a delivery (`deliveries.edit`) puts the blocks back. Cancelling an order (`orders.cancel`, with a reason) needs its payments and deliveries voided first. Lines lock once any delivery exists.
- Visibility: orders are own-only unless `records.view_all`; deliveries follow the order's owner.
- Menu: Sales group (Orders, Deliveries) first. Machines, Machine downtime, Vehicles and Drivers are no longer in the sidebar (still reachable by address; production still needs a machine, 3 are seeded). Products screen shows blocks; raw materials are a second tab. Home has quick buttons (New order, Record delivery, production, purchase, expense).
- Orders list: collected / still owed / blocks to deliver tiles, bar of blocks still to deliver per product, per-order paid and delivered progress bars, CSV export. Deliveries list: blocks out per day chart and per block bars.
- Bug caught: orders loaded with prefetch have stale totals after saving; services re-read the order fresh (test covers it).
- Not built yet in this area: receipts (printing and the countdown), customer statement, delivery notes, order edit after delivery.

## Sprint 5.1: changes from dr_doak's own testing notes (2026-12-02)
His observations after using Sprint 5, all done:
- Raw materials (cement, quarry dust) are not products: Products now lists blocks only; a new **Raw materials** screen sits under a new **Inventory** menu group (Stock, Procurement, Raw materials). Purchases screen renamed Procurement.
- Cement has no size or type: it has **brand** and **grade** (new fields; shown as "Cement (Dangote 42.5R)"), is always counted in **bags** (unit locked), has **no selling price**, and a **low-stock level of 15 bags** (set by migration).
- Quarry dust: only a name. It is **not stock-tracked** (`Product.track_stock=False`): purchases and production no longer write dust into the ledger. The Stock screen shows "Quarry dust bought" for the last 7/30/90/365 days instead. Production still records dust trips used as information.
- Suppliers/procurement: unchanged (each purchase records supplier and material).
- **Order or sale**: New order or sale has "Save as". An order is saved to deliver and be paid for later; a sale is sold and delivered the same day (delivery of all lines is recorded on the sale date, stock goes down). Sales are numbered SAL-0001, orders ORD-0001. Needs `deliveries.add` to choose sale. A sale with money owed follows the same credit rule (needs `orders.approve_credit`; admin passes; otherwise nothing is saved). Orders list can filter Orders only / Sales only. Menu label: "Orders and sales".
- Implementation: proxy models `Block` and `RawMaterial` over the same `masters_product` table; migrations masters 0005, orders 0002. 248 tests.
- Upgrading: `python manage.py migrate` (keeps data). Old dust ledger rows stay in the ledger but are no longer shown.

## Sprint 6: what was built (receipts, daily summary, labour pay, reports)
- **Receipts** (app `receipts`): every payment gets a receipt automatically, numbered RC-00001 (prefix is a setting) with no gaps; payments from before Sprint 6 were back-filled by the migration. Voiding a payment voids its receipt, which stays in the list marked Void.
- **Printing rules** (receipts and delivery notes share them): the receipt page has a Print button that opens a printable sheet (browser print, which also saves as PDF). The first print is the original and uses `receipts.issue`; every later print says DUPLICATE (banner and watermark, copy number) and uses `receipts.reprint`. Both can be limited-use: the count goes down at each print, the remaining count shows on the Receipts screen and the button. Admin is never counted. Every print is logged (who, when, copy) and audited. Printing is a POST so a page refresh or a link cannot print by accident. Void receipts and voided deliveries cannot be printed.
- **Delivery notes**: button on the delivery page, number DN-0001 (from the delivery id), same rules, signature lines for the customer and the loader.
- **Order timeline**: panel on the order page with every payment (with receipt number), delivery, void and cancel, with who and when.
- **Daily summary** (Reports > Daily summary): pick a day; money received by method, money spent by category (expenses plus cement and dust bought), labour pay, net (money in minus out), blocks made per machine (with "did not work" days), deliveries. Spent, labour and net show only with `reports.view_costs`.
- **Labour pay** = production pay + delivery payout. Delivery payout is the stored per-delivery figure. Production pay uses two admin settings, `production_pay_per_block` and `production_pay_per_bag`, both 0.00 until the rule is decided (the screen says so).
- **Reports** (11, each with date range, print, and "Download for Excel" as CSV): sales and receipts, unpaid balances, orders and sales, deliveries, production (with yield), machine downtime, stock movement; cost reports (need `reports.view_costs`): cement and dust bought vs used, expenses, labour pay, money by day. CSV needs `reports.export` and is audited. Reports show all records (not own-only): `reports.view` is a manager permission.
- **Home**: Today tiles (received today, blocks made, blocks delivered, still owed) for people with `reports.view`.
- Menu: Receipts under Sales; new Reports group (Daily summary, Reports).
- Bug caught: `uses_left` returns False when a permission was never granted, and `False == 0` in Python, so "never allowed" was reported as "uses run out"; fixed and tested.
- Not built: PDF files made by the server (the browser's Save as PDF is used), real .xlsx files (CSV opens in Excel), customer statement, a profit report that includes the cost of blocks, receipt void as a separate action (it follows the payment).

## Hosting (2026-12-04)
- App now supports Postgres via DATABASE_URL (all 288 tests pass on Postgres 16 and on SQLite), WhiteNoise for static files, gunicorn, HTTPS settings behind Render's proxy, `ensure_admin` command, `build.sh`, `render.yaml`.
- Deploy target: Render, free demo plans (web service + free Postgres, which expires 30 days after creation). Code lives on branch `montrichcon` of kingPhisher007/construction-ms (public repo, no secrets).
- Upgrade to paid plans before real use.
