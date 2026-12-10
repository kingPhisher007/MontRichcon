# Changelog

## Sprint 6: receipts, daily summary, labour pay, reports (2026-12-03)
- New apps `receipts` (Receipt, PrintLog; migration back-fills old payments) and `reports`.
- Numbered receipts per payment, delivery notes, DUPLICATE on reprints, limited-use counts at each print, order timeline.
- Daily summary, labour pay (production pay rate settings, 0 until decided), 11 reports with CSV export, Today tiles on Home.
- Menu: Receipts under Sales, new Reports group. 288 tests (40 new).

## Sprint 5.1: raw materials and sales (2026-12-02)
- Raw materials moved out of Products into their own Inventory screen; cement has brand, grade, bags only, low stock 15; quarry dust is only counted as bought.
- New "Save as order or sale": a sale delivers at once. SAL- numbers, type filter.
- Menu: Inventory group (Stock, Procurement, Raw materials); "Orders and sales".
- 248 tests (12 new).

## Sprint 5: orders, payments, deliveries (2026-12-01)
- App `orders`: Order + lines, Payment, Delivery + lines; stock moves when a delivery is recorded (migration `stock/0003` adds the delivery kind).
- Pay in full, in part or not at all; deliver all at once or in trips; credit delivery needs `orders.approve_credit`; loader payout stored per delivery.
- New Sales menu group; Machines, Machine downtime, Vehicles and Drivers removed from the menu; Products shows blocks with raw materials on a second tab; Home quick buttons.
- Fixed stale totals on prefetched orders after edits. 236 tests (33 new).

## Sprint 4: production, downtime, stock ledger (2026-12-01)
- Apps `stock` and `production`; `Product.role` for cement and quarry dust; ledger back-fill migration for earlier purchases.
- Production records move stock (curing first); purchases now add raw stock; voids and edits are undone by reversing rows.
- Machine board, downtime with reasons, stock screens, opening balance and corrections, home stock panel.
- 203 tests (59 new).

## Sprint 3: purchases and expenses (2026-12-01)
- Apps `procurement` and `expenses`; abstract `VoidableRecord`; `apps/core/records.py` helpers.
- Void-with-reason instead of delete; own-records-only unless `records.view_all`; CSV export behind export permissions.
- Price history, supplier spend, category spend and weekly spend infographics; sidebar Money group.
- Fixed false "date changed" audit entries on unchanged saves.
- 144 tests (45 new).

## Sprint 2: masters and new look (2026-12-01)
- New app `apps.masters`: Product, Machine, Customer (+ CustomerDestination), Supplier, Vehicle, Driver, ExpenseCategory; seed migration.
- Generic list/add/edit/deactivate screens from `apps/masters/registry.py`; services audit every change with old and new values.
- Permissions: new `vehicles.*` and `expenses.manage_categories`; `*.delete` relabelled as deactivate/reactivate.
- UI rewritten in plain CSS and a little JS: light and dark mode, SVG icons and infographics; Bootstrap and CDN removed.
- 99 tests (31 new).

## Sprint 1: skeleton (2026-11-30)
- Django 5.2 project `config`, apps `accounts`, `audit`, `core`.
- Custom `User`; own permission catalogue (`apps/accounts/permissions.py`) with admin-only and limitable flags.
- `UserPermission` grants; services for grant, revoke, set_permissions, apply_template, consume (row-locked countdown).
- Role templates: manager, sales clerk, production supervisor, store keeper, driver.
- Screens: login, home, users list/create/edit (profile, template, permission matrix with receipt counts, password), audit log, settings, plugins.
- Append-only `AuditLog`; login, logout and failed-login recorded (never the password).
- `SiteSetting` and `FeatureFlag` with registry; `feature_required` decorator and `feature_on` template tag.
- `seed_demo` management command; 68 tests.
