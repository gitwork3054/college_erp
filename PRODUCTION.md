# College ERP — production deployment and operational checklist

The existing free Render blueprint remains **demo-only**. Do not enter real college information there. A production instance must use the following settings and a paid persistent volume (or equivalent managed infrastructure). SQLite is suitable for this single-instance deployment; do not scale it horizontally. No actual credentials or personal data belong in GitHub.

## Provision the production instance

1. Create a separate private-access production environment on an HTTPS host. Mount a persistent directory, e.g. `/var/data`. Configure the environment variables below in the hosting dashboard, not in code. Set the start command to `sh start-production.sh`; use `/health` as the health check.
2. Start with an empty real database or migrate a verified existing operational database and **its associated uploads together**. Do not migrate the sample demo records. Take an offline backup before applying migrations. The database, files and backups must not be placed in the source repository.
3. In a trusted shell on that instance run `python -m flask --app app set-password dean`, then repeat for each enabled account. Enter a unique strong password (minimum 12 characters) interactively. Only accounts that have a password set can log in. The command also resets a password and invalidates existing sessions. Share credentials securely with each individual; never use a shared default password.
4. Verify login, department isolation, exports, attachment downloads and the worker before accepting real records. Ensure the college has authorised the personal information stored and set backup/access policies.

| Variable | Setting |
| --- | --- |
| `ERP_DEMO_MODE` | `0` (default; fail closed) |
| `SECRET_KEY` | Unique random secret, at least 32 characters; keep stable across restarts |
| `DATABASE_PATH` | e.g. `/var/data/college_erp.db` |
| `UPLOAD_DIR` | e.g. `/var/data/uploads` |
| `AUTO_BACKUP_DIR` | e.g. `/var/data/backups` (copy backups off the hosting disk to protected storage) |
| `PORT` | Hosting-assigned port |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM` | Optional SMTP server using STARTTLS (default port 587) |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | SMTP credentials if required |
| `SMS_WEBHOOK_URL`, `SMS_WEBHOOK_TOKEN` | Optional HTTPS SMS gateway adapter; bearer auth, JSON body `{to,message,event_id}`. Adapter returns HTTP 2xx on acceptance and should deduplicate by event_id. |

Generate a random secret via `python -c "import secrets; print(secrets.token_hex(32))"` in a trusted shell and save it as a hosting secret.

### Existing accounts

Dean; the six HOD accounts; Civil and Electrical PIO; management for IT, Equipment, Infrastructure, Safety and Maintenance; new `manager_other` (General Management) for uncategorised requests. All other usernames remain unchanged. Roles are determined server-side. Production has no demo autofill, sample seeding or fallback password.

### Notifications and reminders

In-app notifications are per account. PIO reminders are emitted on or after the selected date, once per report/date, to the Dean and respective PIO. The background runner also checks every minute. External delivery uses an outbox with retry; no delivery occurs until the corresponding provider is configured. Send only notification identifiers, not supporting PDFs. Provider acceptance does not establish that a message has reached the recipient. SMTP and SMS integration need provider-specific testing with authorised test recipients.

### Backups

The production worker snapshots the database and referenced PDF attachments daily to AUTO_BACKUP_DIR. A manual snapshot can be created with `python -m flask --app app backup /secure/backup/location`. Monitor free disk space, copy complete snapshots off-site securely and define a retention policy. Test restoration by stopping the service, taking a fresh backup, restoring the database and uploads together to a separate staging instance, and testing records and attachment permissions. A same-disk snapshot alone is not disaster recovery.

### Local tests

Run `python tests/regression.py` and `python tests/production.py` from the repository root. Tests use a temporary database with explicit demo mode. To run the demo manually, set `ERP_DEMO_MODE=1` in the shell first and run `python app.py`. Never deploy demo mode for real college operations.

### Release approval

Before changing the live environment: provision strong per-user passwords, persistent directories, independent off-site backups, HTTPS and configured external providers if desired; run acceptance tests in staging and verify restored data. No external provider or production data is configured by this source change.

### Advanced Workspace release

See [ADVANCED.md](ADVANCED.md). Take a verified backup before the additive schema migration and trial the three phases on staging before using live college records. Activate individual authenticator enrollment for privileged accounts; recover the protected Dean authenticator only through the restricted console (`flask --app app reset-2fa dean`). The persistent database and backups contain sensitive data and authenticator seeds: restrict access and encrypt storage/backups. Enable HTTPS for installable PWA usage. Smart assistance is local rule-based decision support; no external AI service is configured.
