# Mont Richcon Block Factory: system requirements (draft 3, 2026-11-30)

Status: DRAFT for dr_doak to review. Nothing here is built yet. Items marked **[?]** are open questions.
Assumptions are marked **(assumed)**; correct them and they become requirements.
Changes since the earlier drafts are listed in section 9.

## 1. The business
Mont Richcon Block Factory, Ghana. It buys raw materials (cement, quarry dust), makes sandcrete blocks on 3 machines,
and sells and delivers them. Money is in GH₵. Today the owner runs it on a large spreadsheet workbook with many sheets.

Goals: replace the workbook; give the owner a trustworthy view of stock, orders, deliveries, production, money in and
money out; let each staff member do only the jobs the admin allows; produce real reports and receipts; later, a public
website for marketing and WhatsApp orders.

## 2. Products and materials
Finished goods (sandcrete blocks, sizes in inches):
| Size | Hollow | Solid |
|---|---|---|
| 4" | no | yes |
| 5" | yes | yes |
| 6" | yes | yes |
Raw materials: **cement (bags)** and **quarry dust (trips)**. Both purchases record quantity and price (price per bag,
price per trip). Consumables and tools (shovels, wellington boots, gloves, etc.) and utilities (electricity, which is
prepaid) are logged as expenses, not stock.

## 3. Core modules (always on)

**3.1 Orders (robust tracking)**
- One order can have several lines (for example 200 hollow 6" + 100 solid 5").
- Statuses with who and when recorded on every change: New, Confirmed, Part-delivered, Delivered, Cancelled.
- Timeline page per order: every status change, payment, delivery, receipt and note, with user and time.
- Search and filter by customer, status, date, product. Overdue orders highlighted.
- Customer record: name, phone, address, delivery destinations, order history, balance.

**3.2 Deliveries**
- An order can be delivered in several trips. Remaining quantity is always visible.
- Each delivery: date, quantities per line, vehicle, driver, destination, status (Scheduled, Loaded, On the way,
  Delivered, Failed/Returned), received-by name, notes.
- **Stock reduces only when the delivery is marked completed (Delivered).** Until then, the quantity is shown as
  "committed" so nobody promises the same blocks twice.
- Printable delivery note.
- **Own trucks:** the admin keeps a list of vehicles and drivers; each delivery is assigned one of each.
- **Payment rule:** a delivery can be scheduled and loaded only when the order is paid in full, or when someone with the
  "approve credit sale" permission has approved credit for that order (see 3.6).
- **Curing rule:** blocks can go on a delivery only after they have cured (see 3.3).
- **Delivery payout (automatic):** total blocks loaded x a rate that only the admin can change (currently GH₵0.40 per
  block). Shown on the delivery and added to the daily summary.
  **[?] Who is it paid to (loaders, driver, shared)? Is it still paid if the delivery fails?**

**3.3 Production (3 machines)**
- Machines are set up by the admin (Machine 1, 2, 3; names editable; can be retired).
- One production record per machine, per day, per product: good blocks, broken/rejected, cement bags used,
  quarry dust used (trips, fractions allowed), crew, notes.
- **Days a machine does not work are recorded explicitly**: status Worked / Did not work, with a reason
  (breakdown, no power, no materials, no workers, rain, other) and optional hours lost. A blank day is then clearly
  "not entered", never confused with "did not work".
- Raw materials reduce automatically; finished stock increases by good blocks.
- **Yield = blocks produced ÷ cement bags used**, shown per product, per machine, per day/week/month.
  The full calculation will be added later (formula to come from dr_doak). Yield rules are stored as settings so they
  can change without rebuilding anything.
- Reports: output per machine, downtime per machine and reason, utilisation (days worked vs available).
- **Curing:** newly made blocks are "curing" and cannot be sold or delivered until the curing period ends. Default is
  2 days; the admin can change it, and can set a different number per product because it sometimes changes. Stock
  screens show Curing and Available separately.

**3.4 Procurement (raw materials)**
- Log each purchase: date, supplier, item (cement or quarry dust), quantity (bags / trips), unit price, total,
  who received it, payment method, waybill/reference, notes.
- Raw-material stock goes up; low-stock warnings. Price history shown per item and supplier.

**3.5 Daily expenditure**
- Admin and permitted users log any spend: date, category, description, amount, paid by, optional receipt photo.
- Editable categories: tools, safety gear (boots, gloves), electricity (prepaid), fuel, repairs, transport,
  casual labour, misc.
- Totals per day, week, month, category.

**3.6 Payments and the daily calculation**
- Record payments against an order: amount, method (cash, mobile money, bank transfer), date, received by.
  Order shows total, paid, balance.
- **Pay before delivery is the rule.** Exceptions are allowed: a user with the "approve credit sale" permission can
  approve credit for one order (it can be a limited-use permission). The system records who approved it, the amount on
  credit and an optional due date, and keeps each customer's outstanding balance visible on the customer and order pages.
- **Daily summary (automatic):** for any day, the system calculates money received (by method), money spent (by
  category), blocks produced (by machine), deliveries completed, and the net for the day. Nothing typed by hand.
- **Daily labour pay (automatic):** workers' pay for the day is calculated from the day's production using pay rules
  that only the admin can change (a rate per block or per bag, per machine crew), plus the delivery payout from 3.2.
  Confirmed: the daily figures cover both workers' pay and customer takings. **[?] What is the production pay rule?** The rule is
  configurable, so the exact formula can be added later.

**3.7 Receipts**
- Every payment gets an auto-numbered receipt (own number series, no gaps): company name, date, customer,
  order, amount, method, balance, issued by.
- Print or save as PDF. Reprints are marked DUPLICATE. A receipt can be voided only with a reason and permission;
  voided numbers stay visible.
- Delivery notes follow the same numbering and printing rules.

**3.8 Stock**
- Stock is never edited directly. Every change is a record (production, delivery, purchase, adjustment, return) and the
  current quantity is calculated from them, so every number can be traced.
- Manual adjustments need a reason and a permission.

**3.9 Reports (a real report system)**
Date-range and filter on every report; view on screen, print, export to Excel and PDF.
Sales and receipts; unpaid balances by customer; orders by status; deliveries; production by machine, product, day;
yield; machine downtime; raw-material purchases vs usage (shows loss); expenses by category; stock movement;
daily summary; labour pay. Dashboard shows today's key numbers.

**3.10 Users, roles and permissions**
- The admin creates users and chooses exactly what each can do, per module and per action: view, add, edit, delete,
  approve/cancel, approve credit sale, export, print/reprint, see costs and profit, change prices, see only own records.
- Role templates (Admin, Manager, Sales clerk, Production supervisor, Store keeper, Driver) as a starting point,
  then adjust per person.
- **Admin can do everything any user can.**
- **Limited-use permissions:** the admin can grant a permission for a set number of uses (for example "may delete 3
  records" or "may edit prices 5 times"). Each use counts down; when it reaches zero the permission ends and the admin
  must grant it again. The remaining count is visible to both. **[?] Count only, or also an expiry time (for example
  "this week")?**
- Audit log: who created, changed or deleted what, and when, including every limited-use permission used. Not editable.

## 4. Plugins (switched on by the admin in Settings)
A plugin is a separate module, hidden and inactive until enabled. Disabled plugins have no menu entries and their pages
are blocked. **Wanted soon:**
| Plugin | What it adds |
|---|---|
| SMS / WhatsApp notifications | Messages to customers at confirmed, dispatched, delivered |
| Spreadsheet import | Reads the old workbook (many sheets) into the new system, sheet by sheet, with a preview before saving |
| Payroll and casual labour | Workers, wages, advances, pay history (builds on the daily labour pay in 3.6) |
| Quotes and invoices | Quote, then order, then invoice; printable PDFs |

**Later, only if needed:** full customer ledger with statements and ageing, proof of delivery (photo and signature), customer tracking link,
vehicles and drivers (trip costs, fuel, maintenance), supplier payables, price lists and discounts, multi-site.

## 5. Public website (separate phase, after the core system)
- Marketing site for Mont Richcon Block Factory: home, products and sizes, gallery, about, location and map, contact.
- Product list and prices can come from the system's database, so the site is never out of date.
- **Order taking via WhatsApp:** first a "Order on WhatsApp" button that opens a chat with the order pre-filled
  (works immediately, no approval needed). Later, enquiries can arrive in the system as draft orders for staff to
  confirm (needs WhatsApp Business API approval from Meta, so it is a plugin).
- **[?]** Needed for the site: logo, business phone/WhatsApp number, address, photos. (The directory listing page you
  linked could not be opened from here, so please send these directly.)

## 6. What other businesses of this type include
Research summary (sources below). Items already above are not repeated.
- Delivery software for building suppliers: customer-visible tracking, delivery windows, driver app that works with
  poor signal, proof of delivery with photos and signature, SMS/WhatsApp at each stage.
- Small-manufacturer inventory: which raw materials went into which products, low-stock alerts, batch tracking,
  order costing.
- Building-materials suppliers: quote-to-invoice in one step, customer statements, load scheduling, purchase history
  to avoid stock-outs.

## 7. Technical approach (proposed)
- Python + Django (current LTS), PostgreSQL (SQLite for the first local runs), server-rendered pages with Bootstrap 5
  and HTMX. No heavy JavaScript framework.
- Django provides login, password hashing, CSRF, permissions and migrations. We add the business logic.
- Limited-use permissions are a small custom model (user, permission, uses left) checked in one place, so no view can
  forget to check it.
- Each module is a Django app. Plugins are apps behind an on/off switch stored in the database.
- All stock changes go through one service function inside a database transaction with row locking.
- Receipts and reports: PDF generation (WeasyPrint or ReportLab) and Excel export (openpyxl).
- Tests for stock, order, delivery, daily calculation and permission logic before the screens.
- Local first (Fedora, current setup). Hosting decided later.

## 8. Build order (each step ends with something testable)
1. Project skeleton, users, roles, permissions (including limited-use), audit log.
2. Products, machines, customers, suppliers, expense categories.
3. Procurement and expenses.
4. Production per machine, downtime, stock ledger.
5. Orders with lines, payments, receipts, timeline.
6. Deliveries (stock moves on completion).
7. Daily summary, labour pay, dashboard, reports.
8. Plugin switch, then spreadsheet import (needs the workbook), then notifications, payroll, quotes/invoices.
9. Public website and WhatsApp order button.
10. Polish, README, backups, hosting.

## 9. Changes since draft 1
Quarry dust in trips with price per trip; stock reduces on delivery completion; 3 machines with explicit downtime;
yield defined as blocks ÷ bags (full formula later); electricity (prepaid) added as an expense category; receipts and a
full report system made core; limited-use permissions; four plugins moved to "wanted soon"; public website and
WhatsApp ordering added as a later phase; company name added.

Draft 3: own trucks; delivery payout rule (blocks loaded x admin-set rate, currently GH₵0.40); 2-day curing period
(admin-changeable) before blocks are available; pay-before-delivery rule with approved credit exceptions; sizes
confirmed in inches.

## 10. Open questions (summary)
1. Delivery payout (GH₵0.40 per block loaded): who is it paid to (loaders, driver, shared)? Paid if the delivery fails?
2. Limited-use permissions: count only, or also an expiry time?
3. Do you charge customers for delivery, or is it included in the block price?
4. Production pay rule: so much per block, per bag, or per machine crew? (can be added later)
5. Credit sales: is there a limit per customer, and a usual due date?
6. Curing: is the 2-day period the same for all five products?
7. The old workbook (names and phone numbers removed), and logo, phone, address, photos for the website.

## Sources
- Detrack, construction logistics software: https://www.detrack.com/blog/construction-logistics-software
- MRPeasy, material tracking: https://www.mrpeasy.com/material-tracking-software/
- ECI Solutions, building materials supply: https://ecisolutions.com/industries/building-supply/building-materials-supply
