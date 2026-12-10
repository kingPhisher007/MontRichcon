# Mont Richcon Block Factory: brief for the local coding agent

Read this, `status.md` and `docs/REQUIREMENTS.md` first. This is the shared context between:
- **dr_doak**: owner, decides, runs the machine, relays between agents.
- **Claude (claude.ai chat)**: architect and reviewer. Plans each sprint, writes code, reviews results. Does not see the machine, only what dr_doak pastes back.
- **You (local agent)**: apply Claude's code, run commands and tests, report raw output.

## Stack and layout
Python 3 + Django 5.2 LTS, SQLite for now (PostgreSQL later), server-rendered templates, plain CSS in `static/css/app.css` (light and dark), no CSS framework, no CDN.
```
config/        settings, urls
apps/accounts  User, permission catalogue, grants, limited-use counting, user screens
apps/audit     append-only AuditLog and the single log() function
apps/core      settings and plugin switch, home page, `ui` template tags (icons, block glyph)
apps/stock     stock ledger (append-only); only apps/stock/services.py writes it
apps/production  production records and machine downtime
apps/procurement  purchases of cement and quarry dust
apps/expenses  daily expenses
apps/masters   products, machines, customers, suppliers, vehicles, drivers, expense categories (registry.py drives it)
static/        css and js
templates/     all HTML
docs/          REQUIREMENTS.md, DECISIONS.md, NEXT_CHAT.md
status.md      current state: update after every sprint
```
The old PHP app in `~/Projects/construction-ms` is reference only.

## Rules that must not be broken
1. **Permissions:** every view is protected with `permission_required("module.action")` or `admin_required`. New permissions go in `apps/accounts/permissions.py`. The admin is `is_superuser`. Settings and user management are admin-only and can never be granted.
2. **Limited use:** only `receipts.issue` and `receipts.reprint` count down (`limitable=True`). Use `services.consume(user, code)` at the moment of use. Everything else is permanent until revoked.
3. **Audit:** every create, change, delete, status change and permission use calls `apps.audit.service.log(...)`. Never log passwords. Audit rows are never edited or deleted.
4. **Business logic lives in `services.py` files**, not in views. Views only read input, call a service, and render.
5. **Stock is a ledger** (from Sprint 3): never edit a stock number; write movement records inside a transaction with row locking.
6. **Settings** (curing days, delivery payout rate, ...) come from `apps.core.services.get_setting(...)`. Never hard-code them.
7. **Plugins** are hidden and blocked until the admin switches them on (`feature_required`, `feature_on`).
8. **No secrets in git.** Configuration comes from `.env` (git-ignored) or environment variables.
9. **Tests:** every feature ships with tests, and `python manage.py test` must pass before reporting a sprint done.

## Working agreement
- One sprint at a time (see `status.md`). Do not start the next until dr_doak says the current one passed.
- Claude sends a task block per sprint: files, migrations, test steps, expected results.
- Apply it, run `python manage.py check`, `python manage.py makemigrations --check`, and `python manage.py test`.
- Report back: commands run, raw output, anything that failed (full traceback), and anything you changed that Claude did not ask for.
- If Claude's code does not fit the repo, report the mismatch. Do not improvise silently.
- One git branch per sprint (`sprint-2-masters`), merged to `main` when dr_doak confirms.
- Update `status.md` at the end of each sprint.
- dr_doak prefers minimal, non-automated setups: no extra frameworks, nothing that starts at boot.
- UI rules: use the CSS tokens in `static/css/app.css` (never hard-code colours), keep light and dark working, draw infographics as inline SVG or CSS (no chart library), and never colour alone: pair it with a label or shape.
- Money records (`VoidableRecord`): never delete; void with a reason through `apps/core/records.py`; filter lists with `records.visible_to`; CSV goes through `records.csv_response`.
- A model date with a callable default needs `show_hidden_initial = False` in its form, or every save looks changed.
- Stock: never write StockMovement rows outside `apps/stock/services.py`; a record that changes stock must reverse its old movements and post new ones in the same transaction.
