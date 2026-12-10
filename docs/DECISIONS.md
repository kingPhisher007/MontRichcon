# Decisions log

| Date | Decision | Why |
|---|---|---|
| 2026-11-30 | Rewrite in Python/Django instead of patching the PHP app | Old app had double stock updates, no product/user screens, no permissions; Django gives auth, CSRF, migrations; fits dr_doak's Python and DevOps path; pandas/openpyxl for the spreadsheet import |
| 2026-11-30 | Own permission system, not Django groups | Need use counts on receipts, admin-only codes, per-user choices and a full audit trail |
| 2026-11-30 | Django admin site not installed | Own screens give per-permission control; smaller attack surface |
| 2026-11-30 | Stock reduces when a delivery is completed | dr_doak's rule; blocks not yet delivered are "committed" |
| 2026-11-30 | Curing 2 days, one setting for all products | dr_doak: same for all, sometimes changes |
| 2026-11-30 | Delivery payout = blocks loaded x admin-only rate (0.40) | dr_doak's rule; paid to the loader team including the driver |
| 2026-11-30 | Pay before delivery, credit by approval | dr_doak's rule; permission `orders.approve_credit` |
| 2026-11-30 | No separate delivery fee; far deliveries get a higher price per block | dr_doak's practice; needs `orders.change_price` |
| 2026-11-30 | Only receipts permissions have a countdown | dr_doak: everything else permanent until revoked |
| 2026-11-30 | SQLite for local dev, PostgreSQL later | Simple start; real locking needs a server database |
| 2026-11-30 | Login throttling and 2FA postponed | Not needed locally; add before hosting |
| 2026-12-01 | Plain CSS and a little JS instead of Bootstrap; dark mode follows the system with a manual toggle | dr_doak wants a modern vanilla look, dark mode, and no internet needed in the browser |
| 2026-12-01 | Infographics drawn server-side as SVG/CSS | No chart library to install or load; works offline; accessible text alternatives |
| 2026-12-01 | Masters are deactivated, never deleted; `*.delete` permission means deactivate | Orders, deliveries and reports must keep pointing at them |
| 2026-12-01 | Generic master views guard by the permission named in `registry.py` | Same rule as permission_required, without seven copies of each view; a test proves every list blocks users with no permissions |
| 2026-12-01 | Seeded block prices left empty | Real prices are dr_doak's to enter; none invented |
| 2026-12-01 | Money records are voided with a reason, never deleted | Audit trail and totals must stay explainable; void rows stay visible and stop counting |
| 2026-12-01 | Without `records.view_all` users see only their own purchases and expenses | Uses the permission already in the catalogue; totals follow what the user can see |
| 2026-12-01 | Default date filter is the last 30 days, not the calendar month | A month view is almost empty on the 1st |
| 2026-12-01 | Receipt photo on expenses deferred | Needs file storage and backups; decide when hosting is chosen |
| 2026-12-01 | Purchase total is always computed on the server | Browser preview is only a convenience |

| 2026-12-01 | Stock is an append-only ledger; mistakes are undone by reversing rows | Every number can be traced; no one edits stock directly |
| 2026-12-01 | Negative stock is allowed with a loud warning | A supervisor may record production before purchases are entered; blocking would lose data |
| 2026-12-01 | Opening balance is an adjustment entry with a reason (permission `stock.adjust`) | Answers how old stock enters the ledger without a special import |
| 2026-12-01 | Cement and quarry dust are found by a hidden `role`, not by name | Renaming a product must not break production |
| 2026-12-01 | Production and downtime are visible to everyone with `production.view` | Supervisors on different shifts must see each other's records; own-only visibility stays for money records |
| 2026-12-01 | Blank machine days are shown as "not entered" | Gaps should stand out; downtime must be recorded explicitly |
| 2026-12-01 | Rejected blocks are recorded but never enter stock | They cannot be sold |
| 2026-12-01 | An order is just a promise; payments and deliveries are separate records against it | Customers pay in full, in part or not at all, and take blocks at once or in trips; one model covers every mix |
| 2026-12-01 | Stock goes down when a delivery is recorded, not when the order is placed | Matches dr_doak's rule that stock reduces on delivery |
| 2026-12-01 | Delivering while money is owed needs `orders.approve_credit`; admin always passes | Pay-before-delivery is the rule; credit is the exception someone must own |
| 2026-12-01 | Order lines lock once any delivery exists | Changing quantities under delivered blocks would make the ledger lie; void the delivery first |
| 2026-12-01 | An order is cancelled by voiding it, after its payments and deliveries are voided | Money and stock must be accounted for first |
| 2026-12-01 | Voiding payments uses `orders.cancel` | Avoids adding a permission before receipts are designed |
| 2026-12-01 | Machines, downtime, vehicles and drivers hidden from the menu (not removed) | dr_doak does not use them day to day; production still records a machine, and the data is kept |
| 2026-12-01 | Products screen shows blocks only; raw materials on a second tab | dr_doak: products are only blocks, cement and dust are raw materials |
| 2026-12-01 | Receipts moved to Sprint 6 | Orders and deliveries were what blocked daily use |


| 2026-12-02 | Products screen is blocks only; Raw materials is its own screen under Inventory | dr_doak: cement and quarry dust are not sold, so they are not products |
| 2026-12-02 | Cement is identified by brand and grade, counted in bags, no price; low stock 15 bags | dr_doak's testing notes |
| 2026-12-02 | Quarry dust is not stock-tracked; only purchases per period are shown | dr_doak will not monitor dust levels, only how much was bought in a period |
| 2026-12-02 | A sale is an order with one delivery of everything recorded at once | One model, one set of rules for payments, credit and stock |
| 2026-12-03 | One receipt per payment, numbered from its own id with a prefix setting | Gapless numbers with nothing to type; voided receipts stay visible |
| 2026-12-03 | First print = original (`receipts.issue`), later prints = DUPLICATE (`receipts.reprint`); delivery notes follow the same rule | Matches the requirement and uses the existing limited-use permissions |
| 2026-12-03 | Printing is a POST that counts a use, then shows the printable sheet; no server PDF | Counting must not happen on a plain link; the browser can save as PDF without a new dependency |
| 2026-12-03 | Voiding a payment voids its receipt (no separate void action) | One void path keeps money and receipts in step; `receipts.void` stays unused for now |
| 2026-12-03 | Production pay = rate per good block + rate per cement bag, both 0 until dr_doak decides | His rule is still open; the settings let him set it without a code change |
| 2026-12-03 | Cost reports (expenses, labour, money by day, materials) need `reports.view_costs` | Pay and costs are admin-level information |
| 2026-12-03 | Reports export CSV, not .xlsx | Opens in Excel, no extra library; real .xlsx can be added later |
| 2026-12-04 | Host on Render with Postgres; DATABASE_URL switches the database, SQLite stays the local default | dr_doak wants it hosted; free plans for a demo, paid plans for real data |
