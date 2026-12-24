# College ERP — Temporary Web Showcase

This is a separate browser-compatible showcase of the College ERP desktop application. The original PySide6 files are not modified.

## Latest web features

- Blue and white login with opening logo animation, connecting dots, and light/dark modes
- Compact dashboard with a circular profile menu and dimensional module icons
- Home welcome panel, animated campus network, card lighting and live local clock
- Motion pause control and reduced-motion support
- Font settings scale text only, preserving spacing and sidebar height
- Direct native dialogs for adding and opening complaint, inventory and PIO entries
- Every entry is viewable within existing role visibility; only its creator or the Dean can edit
- Archived content follows the same creator-or-Dean editing rule

- Complete English/Gujarati interface switching with saved preferences
- Working Remember username option in the browser
- Clickable KPI cards, complaint rows and department cards
- Complaint and inventory creation with optional PDF attachments
- Dean status updates, remarks and record deletion
- Settings for language, display density, font size, font weight and delete confirmation
- Premium boxed responsive UI with accessible motion and hover effects
- SQLite-backed demo records and role-based Dean/HOD/PIO access
- Civil and Electrical PIO demand/calendar reports
- Dean-only CSV and letterhead PDF downloads for the last 15, 30, 60 or custom days
- Live in-app notifications routed to the Dean and responsible department account
- Notifications for new entries, edits, status changes, completion and deletion
- Clickable colour-coded notifications that open the affected record
- Sender-excluded routing to the Dean and relevant IT/Infrastructure/other management team
- PDF or CSV format selection for complaint, inventory and PIO downloads

## Demo access

All demo account usernames are available from the role selector on the demo login screen. Demo access requires a runtime-configured password (`ERP_DEMO_PASSWORD`, at least 12 characters), which is never included in the repository or autofilled. For operational use, disable demo mode and provision individual passwords as described in PRODUCTION.md.

## Test locally (demo only)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:ERP_DEMO_MODE="1"
$env:ERP_DEMO_PASSWORD = Read-Host "Enter a strong demo password (12+ characters)" -MaskInput
python app.py
```

Open `http://127.0.0.1:5000`.

## Upload to GitHub

Create an empty GitHub repository, then run inside this folder:

```powershell
git init
git add .
git commit -m "College ERP web showcase"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

## Deploy on Render

1. Sign in to Render and choose **New > Blueprint**.
2. Connect the GitHub repository.
3. Select the repository and click **Apply**.
4. Render reads `render.yaml` and deploys the app.
5. Open the generated `onrender.com` URL.

The free Render service may sleep when inactive and take a short time to open again.

## Showcase limitation

This showcase uses SQLite. Data persists locally, but Render's free filesystem is ephemeral and may reset during redeployment or service replacement. Use Render Postgres or another managed database before production use.

## Blue interface with original workflow

Original backend and permissions retained. Complaint, inventory, PIO, notifications and archive entries open their existing detail views. Every record table includes an Open action. Dashboard supports light and dark appearance in the header and Settings; the circular profile opens account information, preferences and sign-out. Blue sign-in, role autofill, logo intro and connecting dots are retained.

## Creator permissions

New complaints and inventory requests store the authenticated username in created_by; PIO reports already record it. All changes are enforced server-side: only the creator or Dean can edit or archive an entry. Users in the same department gain no edit permission merely from department membership. Legacy records with no recorded creator are Dean-only. Archive content edits preserve archive status and timestamps. The Dean retains status/remarks control. PIO entries support their own native detail/edit dialog and archive table.

## Production readiness

See [PRODUCTION.md](PRODUCTION.md) for the separate production configuration, individual password provisioning, persistent storage, notification worker and backup setup. This free showcase is demo-only.

## Phased advanced ERP workspace

See [ADVANCED.md](ADVANCED.md) for the new approvals and collaboration, account governance and 2FA, assets, stock, purchasing, budgets, documents, scoped insights, PWA and role-permission matrix. The compact Workspace area keeps the existing sidebar uncluttered. Use the three isolated automated regression suites before release.
