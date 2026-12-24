# Advanced ERP workspace — phased release

The existing modules remain in the main navigation. Open **Workspace** to access only the tabs available to your account. The existing complaint/inventory/PIO views continue to support legacy records.

## Phase 1 — governance and collaboration

- **Work:** browse a searchable list or drag cards between authorized workflow stages. Dean approves/assigns a responsible staff member and a due date. The assignee starts and submits evidence; the Dean or the originating HOD verifies, returns, or closes the work. PIO reports are verified by the Dean. Existing records enter formal workflow when first assigned or rejected. Direct status/routing changes and archival are blocked while a formal workflow is active.
- Select records for common authorized bulk actions. Only the Dean can export selected work as CSV.
- Discussion on each record supports PDF evidence and mentions of staff who already have access. Unauthorized attachments cannot be downloaded.
- **Administration:** Dean adds staff, restricts their allowed modules, resets staff passwords/authenticator enrollment, and disables accounts. Changes revoke existing sessions. Fixed role boundaries cannot be expanded with module flags. Dean recovery remains console-only.
- Audit history includes the actor, timestamp, entity, action and available before/after values. Existing records are captured from the point of migration, not reconstructed retroactively.
- **Security:** optional TOTP authenticator enrollment, with current-password verification and replay protection. Enable for every privileged production account. Save recovery procedures in a restricted location. For authorized console recovery use `flask --app app reset-2fa USERNAME`.

## Phase 2 — operations

- **Assets & maintenance:** asset register, warranty date, serial/location, print-ready equipment QR that opens the authorized asset record (sign-in required), linked complaints, scheduled/recurring preventive tasks, and completion history.
- **Stock:** item balances, opening stock and consumption/replenishment ledger, low-stock notifications and negative-balance prevention.
- **Purchasing:** purchase requests, vendor quotations, Dean selects and approves a quotation against an allocated budget, authorized management orders, Dean records payment. This records payment status; it does not initiate banking transactions.
- **Budgets:** department/year allocation, committed, paid and remaining amounts. Only Dean sets allocations.
- **Documents:** department/category PDF circulars, with Dean-only college-wide publishing. File downloads are authorization checked.
- **PWA:** installable on supported HTTPS browsers. Offline mode shows a public reconnect page; sensitive records are not cached and offline editing is intentionally unsupported.

## Phase 3 — analytics and smart assistance

- Role-scoped counts, pending work, overdue deadlines, department resolution percentages and a weekly Dean summary notification.
- Rule-based category/priority recommendations for complaint forms, title similarity for potential duplicates, and a local question assistant that summarizes authorized live records.
- Repeat asset issue warnings (two or more linked issues in 90 days), upcoming preventive tasks, and suggested replenishment for items at or below minimum stock.
- This is transparent local decision support, **not a generative AI model or trained forecasting service**. No college records are sent to external AI providers. Recommendations require human review.

## Default permission boundaries

| Module | Dean | HOD | PIO | Management |
|---|---|---|---|---|
| Core records and work | All | Own department complaints/inventory | Own Civil/Electrical PIO reports | Own category complaints/inventory |
| Work transitions | Assign, reject, verify, return | Verify/return own department | Start/submit assigned | Start/submit assigned |
| Assets/maintenance | All/edit | Own department read, raise issues | Own department edit | Own category edit |
| Stock | All/edit | Own department read | None | Own category edit |
| Purchasing | All/quotes/approval/order/payment | Own department requests | None | Own category requests/quotes/order |
| Budgets | All/edit | Own department read | None | None |
| Documents | All/publish | Own department & college-wide | Own department & college-wide | Own category & college-wide |
| Insights/search | All | Authorized records only | Authorized records only | Authorized records only |
| User management/audit/CSV exports | Yes | No | No | No |
| Account security | Own | Own | Own | Own |

These are server-side checks, not merely hidden buttons. Module restrictions can further reduce access. Security and personal settings remain available.

## Release and verification

Run in a disposable demo database:

```sh
pip install -r requirements.txt
python tests/regression.py
python tests/production.py
python tests/advanced_regression.py
```

See [PRODUCTION.md](PRODUCTION.md) before live adoption. Deploy to a staging instance with a copy of the current database, verify migration/restore, configure real notifications and stable persistent storage, provision individual passwords, enable 2FA and obtain college acceptance. The existing production worker also runs deadline escalation, maintenance and stock alerts and Monday summaries. No separate external scheduler is necessary if that worker is running.

## College revision — December 2026
- Department catalogue now includes Accounts, Program, Girls Hostel, Boys Hostel, Administration, Student Section, PA to Dean, Skill Lab and Store. Dean creates individual department-scoped staff accounts through Administration; no additional shared demo passwords or automatic elevated accounts are created.
- Complaint content can be edited by HODs in their own department; archive/delete remains creator-or-Dean, status and assignment remain governed by workflow permissions.
- Inventory request UI is presented as Demands. Records and stock history are retained. Demand estimates use integer paise. PIU is the display name for Project Implementation Unit; stored PIO role, IDs, username and routes remain compatible.
- Per-user, per-module server-side drafts contain form fields only, not uploaded PDFs or authorization PINs. Reattach files when submitting. HODs can enroll a separate six-digit PIN using their current password. Once enrolled, sending complaints, demands and condemnations and verifying/returning work requires the PIN; five invalid attempts temporarily lock PIN verification.
- Role-scoped print preview supports college letterhead, plain paper and preprinted stationery. Weekly, custom and department-wide reporting; existing Dean CSV export remains available. Printed complaint and demand forms omit their record number, and display the physical-copy instruction.
- Condemnation requests are submitted by department staff and approved/rejected by Dean. They do not automatically dispose of stock.
- Existing logo retained pending official assets. Store superadmin powers are not granted without a confirmed permission matrix. Separate Visual Per. billing/GST notes not implemented as part of the college ERP without confirmation.
