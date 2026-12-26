import os
import sys
import sqlite3
import csv
import secrets
import time
import re
import hashlib
import json
import smtplib
import ssl
import shutil
import urllib.request
from email.message import EmailMessage
from xml.sax.saxutils import escape
import click
from pypdf import PdfReader
from werkzeug.security import generate_password_hash, check_password_hash
from io import BytesIO, StringIO
from datetime import date, datetime, timedelta
from functools import wraps
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

from gujarati import convert as gujarati_convert, RECORD_FIELDS as GUJARATI_RECORD_FIELDS

from flask import (Flask, Response, flash, jsonify, redirect, render_template,
                   request, send_from_directory, session, url_for, has_request_context)
from werkzeug.utils import secure_filename
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BASE_DIR = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("DATABASE_PATH", BASE_DIR / "college_erp.db"))
UPLOAD_DIR = Path(os.environ.get("UPLOAD_DIR", BASE_DIR / "uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
DATABASE.parent.mkdir(parents=True, exist_ok=True)
DEMO_MODE = os.environ.get("ERP_DEMO_MODE", "0") == "1"
SECRET_KEY = os.environ.get("SECRET_KEY")
DEMO_PASSWORD = os.environ.get("ERP_DEMO_PASSWORD", "")
# Retired visitor username is reserved; old visitor sessions can no longer sign in.
PUBLIC_DEMO_USERNAME = "public_demo"
# Intentionally public showcase passcode, never a staff or production credential.
PUBLIC_DEMO_PASSCODE = "1234"
DEMO_ROLE_PROTECTED_ENDPOINTS = {"advanced.account_create", "advanced.account_change",
    "advanced.two_factor_setup", "advanced.two_factor_confirm", "save_notification_settings"}
if DEMO_MODE and len(DEMO_PASSWORD) < 12:
    raise RuntimeError("Demo mode requires ERP_DEMO_PASSWORD of at least 12 characters, configured securely at runtime.")
if not DEMO_MODE and (not SECRET_KEY or len(SECRET_KEY) < 32):
    raise RuntimeError("Production requires a unique SECRET_KEY of at least 32 characters.")
if not DEMO_MODE and (not os.environ.get("DATABASE_PATH") or not os.environ.get("UPLOAD_DIR")):
    raise RuntimeError("Production requires explicit persistent DATABASE_PATH and UPLOAD_DIR.")

app = Flask(__name__)
app.secret_key = SECRET_KEY or secrets.token_hex(32)
app.config.update(MAX_CONTENT_LENGTH=10 * 1024 * 1024, SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=not DEMO_MODE or os.environ.get("ERP_COOKIE_SECURE") == "1",
                  PERMANENT_SESSION_LIFETIME=timedelta(hours=8))

USERS = {
    "dean": {"role": "Dean", "department": None, "name": "College Dean"},
    "hod_anatomy": {"role": "HOD", "department": "Anatomy", "name": "Anatomy HOD"},
    "hod_physiology": {"role": "HOD", "department": "Physiology", "name": "Physiology HOD"},
    "hod_biochemistry": {"role": "HOD", "department": "Biochemistry", "name": "Biochemistry HOD"},
    "hod_pathology": {"role": "HOD", "department": "Pathology", "name": "Pathology HOD"},
    "hod_microbiology": {"role": "HOD", "department": "Microbiology", "name": "Microbiology HOD"},
    "hod_pharmacology": {"role": "HOD", "department": "Pharmacology", "name": "Pharmacology HOD"},
    "pio_civil": {"role": "PIO", "department": "Civil", "name": "Civil PIO"},
    "pio_electrical": {"role": "PIO", "department": "Electrical", "name": "Electrical PIO"},
    "manager_it": {"role": "Management", "department": None, "management_category": "IT", "name": "IT Management"},
    "manager_infrastructure": {"role": "Management", "department": None, "management_category": "Infrastructure", "name": "Infrastructure Management"},
    "manager_equipment": {"role": "Management", "department": None, "management_category": "Equipment", "name": "Equipment Management"},
    "manager_maintenance": {"role": "Management", "department": None, "management_category": "Maintenance", "name": "Maintenance Management"},
    "manager_other": {"role": "Management", "department": None, "management_category": "Other", "name": "General Management"},
    "manager_safety": {"role": "Management", "department": None, "management_category": "Safety", "name": "Safety Management"},
}
DEPARTMENTS = ["Anatomy", "Physiology", "Biochemistry", "Pathology", "Microbiology", "Pharmacology", "Accounts", "Program", "Girls Hostel", "Boys Hostel", "Administration", "Student Section", "PA to Dean", "Skill Lab", "Store"]
PIO_DEPARTMENTS = ["Civil", "Electrical"]
PIO_CATEGORIES = {
    "Civil": ["Pipe", "Flooring", "Civil Work", "Infrastructure", "Safety", "Other"],
    "Electrical": ["Fan", "Plug", "Switchboard", "Infrastructure", "Safety", "Other"],
}
ALLOWED_STATUS = {"Pending", "Received", "Under Review", "Approved", "Rejected", "Resolved", "Completed"}
ALLOWED_PRIORITY = {"Low", "Medium", "High", "Urgent"}
MANAGEMENT_CATEGORIES = ["Equipment", "IT", "Maintenance", "Infrastructure", "Safety", "Other"]



ROLE_MODULES = {
    "Dean": {"complaints","inventory","pio","workflow","assets","stock","purchases","budgets","documents","insights","search","governance"},
    "HOD": {"complaints","inventory","workflow","assets","stock","purchases","budgets","documents","insights","search"},
    "PIO": {"pio","workflow","assets","documents","insights","search"},
    "Management": {"complaints","inventory","workflow","assets","stock","purchases","documents","insights","search"},
}
KIND_MODULE = {"complaints":"complaints","inventory":"inventory","pio":"pio","pio_reports":"pio","pio-reports":"pio"}

def account_from_row(row):
    if not row or not row["active"]:
        return None
    data = dict(row)
    modules = ROLE_MODULES[data["role"]]
    restricted = json.loads(data["modules"]) if data["modules"] is not None else list(modules)
    return {"name":data["name"],"role":data["role"],"department":data["department"],"management_category":data["management_category"],"modules":sorted(modules.intersection(restricted) if data["role"]!="Dean" else modules),"account_version":data["version"]}

def get_account(username, connection=None):
    if not username or username == PUBLIC_DEMO_USERNAME:
        return None
    if connection is None:
        with db() as conn:
            return get_account(username,conn)
    return account_from_row(connection.execute("SELECT * FROM accounts WHERE username=?",(username,)).fetchone())

def all_accounts(connection):
    return {row["username"]:acct for row in connection.execute("SELECT * FROM accounts WHERE active=1") if (acct:=account_from_row(row))}

def permitted(module, identity=None):
    identity = session if identity is None else identity
    return module in identity.get("modules", ROLE_MODULES.get(identity.get("role"),set()))

def auth_stamp(password_row, user):
    return hashlib.sha256(((password_row["password_hash"] if password_row else hashlib.sha256(DEMO_PASSWORD.encode()).hexdigest())+":"+str(user["account_version"])).encode()).hexdigest()


def db():
    connection = sqlite3.connect(DATABASE, timeout=15)
    connection.execute("PRAGMA busy_timeout=15000")
    connection.row_factory = sqlite3.Row
    connection.create_function("erp_actor",0,lambda: session.get("username","system") if has_request_context() else "system")
    return connection


def init_db():
    with db() as connection:
        connection.executescript("""
        CREATE TABLE IF NOT EXISTS accounts (username TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL, department TEXT, management_category TEXT, active INTEGER NOT NULL DEFAULT 1, modules TEXT, version INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS user_passwords (username TEXT PRIMARY KEY, password_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS login_attempts (key TEXT PRIMARY KEY, failures INTEGER NOT NULL, window_start INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS notification_outbox (
          id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL, channel TEXT NOT NULL,
          message TEXT NOT NULL, attempts INTEGER DEFAULT 0, next_attempt INTEGER DEFAULT 0,
          delivered_at INTEGER, last_error TEXT DEFAULT '', record_type TEXT DEFAULT '', record_id TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS reminder_events (record_id TEXT NOT NULL, reminder_date TEXT NOT NULL, PRIMARY KEY(record_id, reminder_date));
        CREATE TABLE IF NOT EXISTS complaints (
          id TEXT PRIMARY KEY, department TEXT NOT NULL, category TEXT NOT NULL,
          subject TEXT NOT NULL, priority TEXT NOT NULL, status TEXT NOT NULL,
          date TEXT NOT NULL, description TEXT NOT NULL, remarks TEXT DEFAULT '', attachment TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS inventory (
          id TEXT PRIMARY KEY, department TEXT NOT NULL, item TEXT NOT NULL,
          quantity INTEGER NOT NULL, priority TEXT NOT NULL, status TEXT NOT NULL,
          date TEXT NOT NULL, reason TEXT NOT NULL, remarks TEXT DEFAULT '', attachment TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS pio_reports (
          id TEXT PRIMARY KEY, department TEXT NOT NULL, category TEXT NOT NULL,
          report_type TEXT NOT NULL, title TEXT NOT NULL, details TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'Pending', report_date TEXT NOT NULL,
          reminder_date TEXT DEFAULT '', recipient TEXT DEFAULT '', created_by TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS notifications (
          id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL,
          message TEXT NOT NULL, created_at TEXT NOT NULL, is_read INTEGER DEFAULT 0,
          record_type TEXT DEFAULT '', record_id TEXT DEFAULT '', event_type TEXT DEFAULT 'update'
        );
        CREATE TABLE IF NOT EXISTS notification_settings (
          username TEXT PRIMARY KEY, email TEXT DEFAULT '', mobile TEXT DEFAULT '',
          in_app INTEGER DEFAULT 1, email_enabled INTEGER DEFAULT 0, sms_enabled INTEGER DEFAULT 0
        );
        """)
        for username, user in USERS.items():
            connection.execute("INSERT OR IGNORE INTO accounts(username,name,role,department,management_category) VALUES (?,?,?,?,?)",(username,user["name"],user["role"],user.get("department"),user.get("management_category")))
        for table in ("complaints", "inventory", "pio_reports"):
            columns = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
            if "created_by" not in columns:
                connection.execute(f"ALTER TABLE {table} ADD COLUMN created_by TEXT DEFAULT ''")
            if "archived" not in columns:
                connection.execute(f"ALTER TABLE {table} ADD COLUMN archived INTEGER DEFAULT 0")
            if "archive_reason" not in columns:
                connection.execute(f"ALTER TABLE {table} ADD COLUMN archive_reason TEXT DEFAULT ''")
            if "archived_at" not in columns:
                connection.execute(f"ALTER TABLE {table} ADD COLUMN archived_at TEXT DEFAULT ''")
            if table == "pio_reports" and "attachment" not in columns:
                connection.execute("ALTER TABLE pio_reports ADD COLUMN attachment TEXT DEFAULT ''")
            if table == "complaints" and "issue_type" not in columns:
                connection.execute("ALTER TABLE complaints ADD COLUMN issue_type TEXT DEFAULT 'Other'")
            if table == "inventory" and "estimated_unit_cost" not in columns:
                connection.execute("ALTER TABLE inventory ADD COLUMN estimated_unit_cost INTEGER DEFAULT 0")
            if table == "inventory" and "category" not in columns:
                connection.execute("ALTER TABLE inventory ADD COLUMN category TEXT DEFAULT 'Other'")
        notification_columns = {row[1] for row in connection.execute("PRAGMA table_info(notifications)")}
        for column, definition in {
            "record_type": "TEXT DEFAULT ''", "record_id": "TEXT DEFAULT ''", "event_type": "TEXT DEFAULT 'update'"
        }.items():
            if column not in notification_columns:
                connection.execute(f"ALTER TABLE notifications ADD COLUMN {column} {definition}")
        if DEMO_MODE and not connection.execute("SELECT 1 FROM complaints LIMIT 1").fetchone():
            complaints = [
                ("CMP-1001", "Anatomy", "Equipment", "Dissection table maintenance", "Urgent", "Pending", "20/08/2026", "A dissection table requires immediate maintenance.", "", ""),
                ("CMP-1002", "Physiology", "IT", "Laboratory projector not working", "Medium", "Under Review", "19/08/2026", "The projector in the physiology laboratory is not working.", "Technical team has been informed.", ""),
                ("CMP-1003", "Biochemistry", "Maintenance", "Laboratory AC servicing required", "Medium", "Resolved", "18/08/2026", "The laboratory AC unit requires servicing.", "Maintenance completed.", ""),
                ("CMP-1004", "Pathology", "Equipment", "Microscope calibration issue", "High", "Received", "18/08/2026", "Laboratory microscopes require calibration.", "", ""),
                ("CMP-1005", "Microbiology", "Infrastructure", "Water leakage near laboratory", "High", "Under Review", "17/08/2026", "Water leakage was reported near the microbiology laboratory.", "Maintenance department notified.", ""),
                ("CMP-1006", "Pharmacology", "Safety", "Loose electrical wiring", "Urgent", "Received", "20/08/2026", "Loose wiring was found near the pharmacology laboratory.", "Immediate inspection requested.", ""),
            ]
            connection.executemany(
                "INSERT INTO complaints (id,department,category,subject,priority,status,date,description,remarks,attachment) VALUES (?,?,?,?,?,?,?,?,?,?)",
                complaints,
            )
        if DEMO_MODE and not connection.execute("SELECT 1 FROM inventory LIMIT 1").fetchone():
            inventory = [
                ("INV-501", "Anatomy", "Equipment", "Dissection Kit", 10, "Urgent", "Pending", "20/08/2026", "Required for anatomy practical sessions.", "", ""),
                ("INV-502", "Physiology", "Equipment", "Digital Spirometer", 5, "Medium", "Approved", "19/08/2026", "Required for physiology demonstrations.", "Approved for purchase.", ""),
                ("INV-503", "Microbiology", "Safety", "Safety Gloves", 50, "High", "Received", "18/08/2026", "Required for laboratory practical sessions.", "", ""),
                ("INV-504", "Pharmacology", "Equipment", "Drug Display Trays", 8, "High", "Pending", "20/08/2026", "Required for pharmacology demonstrations.", "", ""),
            ]
            connection.executemany(
                "INSERT INTO inventory (id,department,category,item,quantity,priority,status,date,reason,remarks,attachment) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                inventory,
            )
        department_migrations = {
            "Hospital": "Anatomy", "Computer Department": "Physiology",
            "Mechanical Department": "Biochemistry", "Electrical Department": "Pathology",
            "Civil Department": "Microbiology"
        }
        for old_name, new_name in department_migrations.items():
            connection.execute("UPDATE complaints SET department=? WHERE department=?", (new_name, old_name))
            connection.execute("UPDATE inventory SET department=? WHERE department=?", (new_name, old_name))
        if DEMO_MODE and not connection.execute("SELECT 1 FROM pio_reports LIMIT 1").fetchone():
            today = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
            connection.executemany(
                "INSERT INTO pio_reports (id,department,category,report_type,title,details,status,report_date,reminder_date,recipient,created_by) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                [
                    ("PIO-1001", "Civil", "Pipe", "Demand", "Laboratory water-line pipe requirement", "Replacement pipes are required for the laboratory block.", "Pending", today, "", "College Dean", "pio_civil"),
                    ("PIO-1002", "Electrical", "Switchboard", "Calendar", "Switchboard inspection schedule", "Inspect switchboards across all academic blocks.", "Scheduled", today, "", "College Dean", "pio_electrical"),
                ],
            )


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def csrf_protect():
    if request.method in {"POST", "PATCH", "DELETE", "PUT"}:
        expected = session.get("csrf", "")
        supplied = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
        if not expected or not secrets.compare_digest(expected, supplied):
            return jsonify(error="Session expired or invalid request. Reload and try again."), 403


def gujarati_request_mode():
    if request.headers.get("X-ERP-Language") != "gu":
        return None
    return request.headers.get("X-ERP-Gujarati-Input", "phonetic")


def convert_gujarati_mapping(data, fields, existing=None):
    mode=gujarati_request_mode()
    if mode not in {"phonetic","english"}:
        return
    for key in fields.intersection(data):
        value=data[key]
        if isinstance(value,str) and len(value)<=10000 and (existing is None or key not in existing.keys() or value != existing[key]):
            data[key]=gujarati_convert(value,mode)


@app.before_request
def convert_gujarati_record_fields():
    # Server-side conversion means the stored record is Gujarati for every reader.
    # Language is an input preference, never an authorization or routing control.
    if request.method not in {"POST","PATCH","PUT"} or request.headers.get("X-ERP-Language") != "gu":
        return
    fields = GUJARATI_RECORD_FIELDS.get(request.endpoint)
    if not fields or not session.get("username"):
        return
    mode = request.headers.get("X-ERP-Gujarati-Input", "phonetic")
    if mode not in {"phonetic","english"}:
        return jsonify(error="Choose a valid Gujarati input mode."),400
    # Edits convert only changed fields, after scoped record lookup.
    if request.endpoint in {"update_record","advanced.update_asset"}:
        return
    if request.is_json:
        data = request.get_json(silent=True)
        if not isinstance(data,dict):
            return
        convert_gujarati_mapping(data,fields)
    else:
        data = request.form.copy()
        for key in fields.intersection(data):
            values = data.getlist(key)
            data.setlist(key,[gujarati_convert(v,mode) if len(v)<=10000 else v for v in values])
        request.form = data


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.path.startswith(("/api/", "/attachments/", "/reports/")) or request.path in {"/", "/dashboard"}:
        response.headers["Cache-Control"] = "no-store"
    return response


def demo_role_eligible(conn, username):
    """Only uncustomized, active seeded accounts can be entered from the public demo."""
    if not DEMO_MODE or username not in USERS or not get_account(username, conn):
        return False
    return not any(conn.execute(sql, (username,)).fetchone() for sql in (
        "SELECT 1 FROM user_passwords WHERE username=?",
        "SELECT 1 FROM account_totp WHERE username=?",
        "SELECT 1 FROM hod_pins WHERE username=?"))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = get_account(session.get("username"))
        if not user or session.get("auth_version") != 2:
            session.clear()
            if request.path.startswith("/api/"):
                return jsonify(error="Sign in again."), 401
            return redirect(url_for("login"))
        with db() as connection:
            row = connection.execute("SELECT password_hash FROM user_passwords WHERE username=?", (session["username"],)).fetchone()
            demo_role_valid = not session.get("demo_role_login") or demo_role_eligible(connection,session["username"])
        stamp = auth_stamp(row,user)
        if not demo_role_valid or not secrets.compare_digest(session.get("auth_stamp", ""), stamp) or (not row and not DEMO_MODE):
            session.clear()
            return (jsonify(error="Sign in again."), 401) if request.path.startswith("/api/") else redirect(url_for("login"))
        session.update(user)
        if session.get("demo_role_login"):
            if request.endpoint in DEMO_ROLE_PROTECTED_ENDPOINTS or (request.endpoint == "college_pin" and request.method != "GET"):
                return jsonify(error="Account and security changes are restricted in public demo sessions."),403
            if request.endpoint == "get_notification_settings":
                return jsonify(error="Notification destinations are private."),403
        # Feature flags can only restrict, never broaden, role permissions.
        kind = (request.view_args or {}).get("kind", "")
        endpoint_modules = {"create_complaint":"complaints","create_inventory":"inventory","create_pio_report":"pio"}
        module = endpoint_modules.get(request.endpoint) or (KIND_MODULE.get(kind) if request.endpoint in {"get_record","update_record","delete_record"} else None)
        if module and not permitted(module):
            return (jsonify(error="Record not available."),404) if request.endpoint == "get_record" else (jsonify(error="Module access disabled."),403)
        return view(*args, **kwargs)
    return wrapped


@app.post("/api/gujarati/convert")
@login_required
def preview_gujarati():
    data=request.get_json(silent=True)
    if not isinstance(data,dict) or not isinstance(data.get("text"),str) or len(data["text"])>10000:
        return jsonify(error="Enter up to 10,000 characters."),400
    mode=data.get("mode","phonetic")
    if mode not in {"phonetic","english"}:
        return jsonify(error="Choose a valid Gujarati input mode."),400
    return jsonify(text=gujarati_convert(data["text"],mode))


def may_view(record, table, identity=None):
    identity = session if identity is None else identity
    role = identity.get("role")
    if not permitted(KIND_MODULE.get(table,table),identity):
        return False
    if role == "Dean":
        return True
    if table == "pio_reports":
        return role == "PIO" and record["department"] == identity.get("department")
    if role == "HOD":
        return record["department"] == identity.get("department")
    if role == "Management":
        return record["category"] == identity.get("management_category")
    return False


def may_edit(record):
    return session.get("role") == "Dean" or bool(record["created_by"] and record["created_by"] == session.get("username")) or (
        "subject" in record.keys() and session.get("role") == "HOD" and record["department"] == session.get("department"))



def record_for_user(row):
    result = dict(row)
    result["can_edit"] = may_edit(row)
    result["can_delete"] = (session.get("role") == "Dean" or row["created_by"] == session.get("username")) and not result.get("archived", 0)
    return result


def visible_rows(table, archived=False):
    if not permitted(KIND_MODULE.get(table,table)):
        return []
    department = session.get("department")
    query, params = f"SELECT * FROM {table} WHERE archived = ?", (1 if archived else 0,)
    if session.get("role") not in {"Dean", "HOD", "Management"}:
        return []
    if session.get("role") == "Management":
        query += " AND category = ?"
        params += (session.get("management_category", ""),)
    elif department:
        query += " AND department = ?"
        params += (department,)
    query += " ORDER BY rowid DESC"
    with db() as connection:
        return [record_for_user(row) for row in connection.execute(query, params)]


def visible_pio_reports(archived=False):
    if not permitted("pio") or session.get("role") not in {"Dean", "PIO"}:
        return []
    query, params = "SELECT * FROM pio_reports WHERE archived=?", (int(archived),)
    if session.get("role") == "PIO":
        query += " AND department=?"
        params += (session.get("department"),)
    query += " ORDER BY report_date DESC, rowid DESC"
    with db() as connection:
        return [record_for_user(row) for row in connection.execute(query, params)]


def notification_preferences(connection, username):
    row = connection.execute("SELECT * FROM notification_settings WHERE username=?", (username,)).fetchone()
    return dict(row) if row else {"email": "", "mobile": "", "in_app": 1, "email_enabled": 0, "sms_enabled": 0}


def notification_allowed(connection, row, identity):
    if not identity:
        return False
    kind = row["record_type"]
    if not kind or not row["record_id"]:
        return True
    table = {"complaints":"complaints","inventory":"inventory","pio":"pio_reports"}.get(kind)
    if table:
        record = connection.execute(f"SELECT * FROM {table} WHERE id=?", (row["record_id"],)).fetchone()
        return bool(record and may_view(record, table, identity))
    from advanced import OPS, operation_scope
    if kind in OPS:
        record = connection.execute(f"SELECT * FROM {OPS[kind]} WHERE id=?", (row["record_id"],)).fetchone()
        return bool(record and operation_scope(record, kind, identity))
    return False


def visible_notifications():
    username = session.get("username", "")
    with db() as connection:
        if not notification_preferences(connection, username)["in_app"]:
            return []
        return [dict(row) for row in connection.execute(
            "SELECT * FROM notifications WHERE username = ? ORDER BY rowid DESC", (username,)
        ) if notification_allowed(connection,row,session)][:30]


def unread_count():
    with db() as connection:
        if not notification_preferences(connection, session["username"])["in_app"]:
            return 0
        return sum(notification_allowed(connection,row,session) for row in connection.execute(
            "SELECT * FROM notifications WHERE username=? AND is_read=0", (session["username"],)))


def add_notification(connection, username, message, record_type="", record_id="", event_type="update"):
    if not get_account(username,connection):
        return
    prefs = notification_preferences(connection, username)
    if prefs["in_app"]:
        connection.execute(
            "INSERT INTO notifications (username,message,created_at,record_type,record_id,event_type) VALUES (?,?,?,?,?,?)",
            (username, message, datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d/%m/%Y, %I:%M %p"), record_type, record_id, event_type),
        )
    if has_request_context() and session.get("demo_role_login"):
        return  # public demo actions never send external email/SMS
    for channel, enabled, destination in (("email", prefs["email_enabled"], prefs["email"]), ("sms", prefs["sms_enabled"], prefs["mobile"])):
        if enabled and destination:
            connection.execute("INSERT INTO notification_outbox (username,channel,message,record_type,record_id) VALUES (?,?,?,?,?)", (username, channel, message, record_type, record_id))


def schedule_due_reminders():
    """Emit each due reminder once, even if web and worker processes run concurrently."""
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        rows = connection.execute("SELECT * FROM pio_reports WHERE archived=0 AND reminder_date != '' AND reminder_date<=?", (today,)).fetchall()
        for row in rows:
            try:
                date.fromisoformat(row["reminder_date"])
            except ValueError:
                continue
            inserted = connection.execute("INSERT OR IGNORE INTO reminder_events VALUES (?,?)", (row["id"], row["reminder_date"])).rowcount
            if inserted:
                notify_related(connection, row["department"], f"Reminder: PIO report {row['id']} is due ({row['reminder_date']})", row["category"], "", "pio", row["id"], "reminder")


def delivery_configured(channel):
    if channel == "email":
        return bool(os.environ.get("SMTP_HOST") and os.environ.get("SMTP_FROM"))
    return bool(os.environ.get("SMS_WEBHOOK_URL", "").startswith("https://") and os.environ.get("SMS_WEBHOOK_TOKEN"))


def send_external(channel, destination, message, event_id):
    if channel == "email":
        email = EmailMessage()
        email["From"] = os.environ["SMTP_FROM"]
        email["To"] = destination
        email["Subject"] = "College ERP notification"
        email.set_content(message + "\nSign in to your College ERP account to view the record.")
        with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "587")), timeout=15) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if os.environ.get("SMTP_USERNAME"):
                smtp.login(os.environ["SMTP_USERNAME"], os.environ["SMTP_PASSWORD"])
            smtp.send_message(email)
    else:
        body = json.dumps({"to": destination, "message": message, "event_id": event_id}).encode()
        req = urllib.request.Request(os.environ["SMS_WEBHOOK_URL"], data=body, headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["SMS_WEBHOOK_TOKEN"]}, method="POST")
        with urllib.request.urlopen(req, timeout=15) as response:
            if not 200 <= response.status < 300:
                raise RuntimeError("SMS gateway rejected notification.")


def process_outbox():
    # One worker per persistent SQLite instance. Reserve jobs for five minutes before network access.
    now = int(time.time())
    with db() as connection:
        candidates = connection.execute("SELECT * FROM notification_outbox WHERE delivered_at IS NULL AND attempts<5 AND next_attempt<=? ORDER BY id LIMIT 100", (now,)).fetchall()
    for row in candidates:
        if not delivery_configured(row["channel"]):
            continue
        with db() as connection:
            claimed = connection.execute("UPDATE notification_outbox SET next_attempt=? WHERE id=? AND delivered_at IS NULL AND next_attempt<=?", (now+300, row["id"], now)).rowcount
            prefs = notification_preferences(connection, row["username"])
            allowed = notification_allowed(connection,row,get_account(row["username"],connection))
        if not claimed:
            continue
        channel = row["channel"]
        destination = prefs["email" if channel=="email" else "mobile"]
        if not allowed or not prefs[channel+"_enabled"] or not destination:
            with db() as connection:
                connection.execute("UPDATE notification_outbox SET delivered_at=?,last_error='Cancelled by preference' WHERE id=?", (now, row["id"]))
            continue
        try:
            send_external(channel, destination, row["message"], row["id"])
            with db() as connection:
                connection.execute("UPDATE notification_outbox SET delivered_at=?,last_error='' WHERE id=?", (int(time.time()), row["id"]))
        except Exception as error:
            with db() as connection:
                connection.execute("UPDATE notification_outbox SET attempts=attempts+1,next_attempt=?,last_error=? WHERE id=?", (int(time.time())+min(3600, 60 * 2**row["attempts"]), type(error).__name__, row["id"]))


def backup_snapshot(destination):
    """Snapshot database and all referenced immutable PDFs, then atomically publish the folder."""
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    name = "erp-backup-" + datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:6]
    target = destination / name
    partial = destination / ("." + name + ".partial")
    partial.mkdir(mode=0o700)
    try:
        source = db()
        try:
            snapshot = sqlite3.connect(partial / "college_erp.db")
            try:
                source.backup(snapshot)
                files = set()
                for table in ("complaints", "inventory", "record_comments", "erp_documents"):
                    files.update(row[0] for row in snapshot.execute(f"SELECT attachment FROM {table} WHERE attachment != ''"))
            finally:
                snapshot.close()
        finally:
            source.close()
        (partial / "uploads").mkdir()
        for filename in files:
            path = UPLOAD_DIR / filename
            if path.parent != UPLOAD_DIR or not path.is_file():
                raise RuntimeError("A referenced attachment is missing. Backup aborted.")
            shutil.copy2(path, partial / "uploads" / filename)
        partial.rename(target)
        return target
    except Exception:
        shutil.rmtree(partial, ignore_errors=True)
        raise


def backup_if_due():
    directory = os.environ.get("AUTO_BACKUP_DIR")
    if not directory:
        return
    today = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y%m%d")
    root = Path(directory)
    if not any(root.glob(f"erp-backup-{today}-*")):
        backup_snapshot(root)


@app.cli.command("run-jobs")
@click.option("--loop", is_flag=True, help="Run reminder, delivery and daily backup jobs every minute.")
def run_jobs(loop):
    while True:
        try:
            schedule_due_reminders()
            from advanced import run_advanced_jobs
            run_advanced_jobs()
            process_outbox()
            backup_if_due()
        except Exception:
            app.logger.exception("ERP background job failed")
            if not loop:
                raise
        if not loop:
            return
        time.sleep(60)


@app.cli.command("backup")
@click.argument("destination", type=click.Path(path_type=Path))
def backup(destination):
    """Create a consistent SQLite snapshot and copy its referenced PDF attachments."""
    click.echo(f"Backup created: {backup_snapshot(destination)}")


def management_username(category):
    with db() as conn:
        return next((name for name,user in all_accounts(conn).items() if user.get("management_category")==category),"")

def notify_related(connection, department, message, category="", actor="", record_type="", record_id="", event_type="update"):
    table={"complaints":"complaints","inventory":"inventory","pio":"pio_reports"}.get(record_type)
    record={"department":department,"category":category}
    for username,user in all_accounts(connection).items():
        if username==actor:
            continue
        if table and may_view(record,table,user):
            add_notification(connection,username,message,record_type,record_id,event_type)

def department_username(department):
    with db() as conn:
        return next((name for name,user in all_accounts(conn).items() if department and user.get("department")==department),"")


def save_pdf(file):
    if not file or not file.filename:
        return ""
    if Path(file.filename).suffix.lower() != ".pdf":
        raise ValueError("Only PDF attachments are allowed.")
    try:
        if not file.stream.read(5) == b"%PDF-":
            raise ValueError("Not a valid PDF file.")
        file.stream.seek(0)
        reader = PdfReader(file.stream, strict=True)
        if reader.is_encrypted or not len(reader.pages):
            raise ValueError("Use an unencrypted PDF with at least one page.")
        file.stream.seek(0)
    except Exception as exc:
        raise ValueError("Only valid, unencrypted PDF documents are allowed.") from exc
    filename = f"{uuid4().hex}_{secure_filename(file.filename) or 'attachment.pdf'}"
    file.save(UPLOAD_DIR / filename)
    return filename


def next_id(connection, table, prefix, start):
    rows = connection.execute(f"SELECT id FROM {table}").fetchall()
    numbers = [int(row[0].split("-")[-1]) for row in rows if row[0].split("-")[-1].isdigit()]
    return f"{prefix}-{max(numbers, default=start) + 1}"


@app.get("/health")
def health():
    try:
        with db() as connection:
            connection.execute("SELECT 1").fetchone()
        return {"status": "ok"}
    except sqlite3.Error:
        return {"status": "unavailable"}, 503


def render_login(prefill=False):
    ticket = ""
    demo_role_passwords = {}
    if DEMO_MODE:
        ticket = session.setdefault("demo_login_ticket", secrets.token_urlsafe(32))
        with db() as conn:
            demo_role_passwords = {u: PUBLIC_DEMO_PASSCODE for u in USERS if demo_role_eligible(conn,u)}
    return render_template("login.html", demo_mode=DEMO_MODE, demo_login_ticket=ticket,
                           public_demo_password=PUBLIC_DEMO_PASSCODE if DEMO_MODE else "",
                           demo_role_passwords=demo_role_passwords,
                           default_demo_username=next(iter(demo_role_passwords), ""),
                           prefill_demo=prefill and DEMO_MODE)


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        user = get_account(username)
        now = int(time.time())
        keys = ("user:" + username[:100], "ip:" + (request.remote_addr or "unknown"))
        with db() as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("DELETE FROM login_attempts WHERE window_start < ?", (now - 900,))
            if any(connection.execute("SELECT 1 FROM login_attempts WHERE key=? AND failures>=?", (key, limit)).fetchone() for key, limit in zip(keys, (10, 60))):
                flash("Too many sign-in attempts. Try again in 15 minutes.", "error")
                return render_login(), 429
            row = connection.execute("SELECT password_hash FROM user_passwords WHERE username=?", (username,)).fetchone()
            valid = bool(user and ((check_password_hash(row["password_hash"], password) if row else DEMO_MODE and username in USERS and secrets.compare_digest(password.encode(), DEMO_PASSWORD.encode()))))
            expected_ticket = session.get("demo_login_ticket","")
            supplied_ticket = request.form.get("demo_login_ticket","")
            public_demo_signin = bool(DEMO_MODE and expected_ticket
                and secrets.compare_digest(expected_ticket.encode(), supplied_ticket.encode())
                and secrets.compare_digest(password.encode(), PUBLIC_DEMO_PASSCODE.encode()))
            demo_role_login = bool(public_demo_signin and demo_role_eligible(connection,username))
            if demo_role_login:
                valid = True
            if valid and not demo_role_login:
                from advanced import verify_login_totp
                valid = verify_login_totp(connection,username,request.form.get("otp",""))
            if valid:
                connection.execute("DELETE FROM login_attempts WHERE key=?", (keys[0],))
                asset_link = session.get("pending_asset")
                session.clear()
                session.update(username=username, auth_version=2, auth_stamp=auth_stamp(row,user), demo_role_login=demo_role_login, **user)
                session.permanent = True
                csrf_token()
                return redirect(url_for("dashboard",asset=asset_link) if asset_link else url_for("dashboard"))
            for key in keys:
                connection.execute("INSERT INTO login_attempts VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET failures=failures+1", (key, 1, now))
        flash("Invalid username or password.", "error")
    return render_login(prefill=request.method == "GET")


@app.cli.command("set-password")
@click.argument("username")
def set_password(username):
    """Set or rotate an individual password without exposing it in shell history."""
    if username == PUBLIC_DEMO_USERNAME or not get_account(username):
        raise click.ClickException("Unknown or inactive account.")
    password = click.prompt("New password", hide_input=True, confirmation_prompt=True)
    if len(password) < 12:
        raise click.ClickException("Use at least 12 characters.")
    with db() as connection:
        connection.execute("INSERT INTO user_passwords VALUES (?,?) ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash", (username, generate_password_hash(password)))
        connection.execute("DELETE FROM login_attempts WHERE key=?", ("user:" + username,))
    click.echo("Password saved.")



@app.cli.command("reset-2fa")
@click.argument("username")
def reset_two_factor(username):
    """Recover an account's authenticator through the trusted hosting console."""
    if username == PUBLIC_DEMO_USERNAME or not get_account(username):
        raise click.ClickException("Unknown or inactive account.")
    if not click.confirm("Remove the authenticator and invalidate all sessions?"):
        return
    with db() as connection:
        connection.execute("DELETE FROM account_totp WHERE username=?", (username,))
        connection.execute("UPDATE accounts SET version=version+1 WHERE username=?", (username,))
        from advanced import audit
        audit(connection,"account",username,"2fa_console_reset",actor="console")
    click.echo("Authenticator reset.")


@app.get("/dashboard")
@login_required
def dashboard():
    schedule_due_reminders()
    from advanced import run_advanced_jobs
    run_advanced_jobs()
    notifications = visible_notifications()
    with db() as connection:
        preferences = {} if session.get("demo_role_login") else notification_preferences(connection, session["username"])
    active_complaints = visible_rows("complaints")
    archived_complaints = visible_rows("complaints", True)
    counted = [r for r in active_complaints + archived_complaints if r["archive_reason"] != "Deleted"]
    resolution = round(100 * sum(r["status"] in {"Resolved", "Completed"} for r in counted) / len(counted)) if counted else 0
    return render_template("dashboard.html", complaints=active_complaints, complaint_resolution=resolution,
                           inventory=visible_rows("inventory"),
                           archived_complaints=archived_complaints,
                           archived_inventory=visible_rows("inventory", archived=True),
                           pio_reports=visible_pio_reports(), archived_pio=visible_pio_reports(True), notifications=notifications,
                           unread_notifications=unread_count(),
                           departments=DEPARTMENTS, pio_departments=PIO_DEPARTMENTS,
                           pio_categories=PIO_CATEGORIES, user=session, notification_preferences=preferences, permitted=permitted)


def dean_required():
    return session.get("role") == "Dean"


@app.post("/api/pio-reports")
@login_required
def create_pio_report():
    if session.get("role") not in {"Dean", "PIO"}:
        return jsonify(error="You cannot create PIO reports."), 403
    department = session.get("department") if session.get("role") == "PIO" else request.form.get("department", "")
    category = request.form.get("category", "").strip()
    report_type = request.form.get("report_type", "Demand").strip()
    title = request.form.get("title", "").strip()
    details = request.form.get("details", "").strip()
    report_date = request.form.get("report_date") or datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    reminder_date = request.form.get("reminder_date", "").strip()
    recipient = request.form.get("recipient", "College Dean").strip()
    if department not in PIO_DEPARTMENTS or category not in PIO_CATEGORIES[department]:
        return jsonify(error="Select a valid PIO department and category."), 400
    if report_type not in {"Demand", "Calendar"} or not title or not details:
        return jsonify(error="Complete all required report fields."), 400
    try:
        report_date = date.fromisoformat(report_date).isoformat()
        if reminder_date:
            reminder_date = date.fromisoformat(reminder_date).isoformat()
    except ValueError:
        return jsonify(error="Enter valid report and reminder dates."), 400
    try:
        attachment = save_pdf(request.files.get("attachment"))
    except ValueError as error:
        return jsonify(error=str(error)), 400
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        report_id = next_id(connection, "pio_reports", "PIO", 1000)
        connection.execute(
            "INSERT INTO pio_reports (id,department,category,report_type,title,details,status,report_date,reminder_date,recipient,created_by,attachment) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (report_id, department, category, report_type, title, details, "Pending" if report_type == "Demand" else "Scheduled", report_date, reminder_date, recipient, session["username"], attachment),
        )
        notify_related(connection, department, f"New {report_type} report {report_id} from {department} PIO", category, session["username"], "pio", report_id, "new")
    return jsonify(ok=True, id=report_id, message="PIU report submitted successfully.")


@app.post("/api/notifications/read")
@login_required
def mark_notifications_read():
    with db() as connection:
        connection.execute("UPDATE notifications SET is_read=1 WHERE username = ?", (session["username"],))
    return jsonify(ok=True, message="Notifications marked as read.")


@app.get("/api/notifications")
@login_required
def notification_feed():
    schedule_due_reminders()
    from advanced import run_advanced_jobs
    run_advanced_jobs()
    notifications = visible_notifications()
    return jsonify(
        notifications=notifications,
        unread=unread_count(),
    )


@app.get("/api/notification-settings")
@login_required
def get_notification_settings():
    with db() as connection:
        return jsonify(notification_preferences(connection, session["username"]))


@app.get("/api/records/<kind>/<item_id>")
@login_required
def get_record(kind, item_id):
    table = {"complaints": "complaints", "inventory": "inventory", "pio": "pio_reports"}.get(kind)
    if not table:
        return jsonify(error="Invalid record type."), 400
    with db() as connection:
        row = connection.execute(f"SELECT * FROM {table} WHERE id=?", (item_id,)).fetchone()
        if not row or not may_view(row, table):
            return jsonify(error="Record not available."), 404
        return jsonify(record=record_for_user(row))


@app.post("/api/notification-settings")
@login_required
def save_notification_settings():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify(error="Invalid preferences."), 400
    email = str(data.get("email", "")).strip()
    mobile = str(data.get("mobile", "")).strip()
    if email and (len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)):
        return jsonify(error="Enter a valid email address."), 400
    if mobile and not re.fullmatch(r"\+?[0-9 ()-]{7,20}", mobile):
        return jsonify(error="Enter a valid phone number."), 400
    if (data.get("email_enabled") and not email) or (data.get("sms_enabled") and not mobile):
        return jsonify(error="Provide contact details for enabled channels."), 400
    if any(key in data and not isinstance(data[key], bool) for key in ("in_app", "email_enabled", "sms_enabled")):
        return jsonify(error="Invalid notification preferences."), 400
    with db() as connection:
        connection.execute(
            "INSERT INTO notification_settings (username,email,mobile,in_app,email_enabled,sms_enabled) VALUES (?,?,?,?,?,?) "
            "ON CONFLICT(username) DO UPDATE SET email=excluded.email,mobile=excluded.mobile,in_app=excluded.in_app,email_enabled=excluded.email_enabled,sms_enabled=excluded.sms_enabled",
            (session["username"], email, mobile, int(bool(data.get("in_app", True))), int(bool(data.get("email_enabled"))), int(bool(data.get("sms_enabled")))),
        )
    return jsonify(ok=True, message="Notification preferences saved.")


def filtered_pio_reports(args):
    clauses, params = [], []
    department = args.get("department", "").strip()
    report_type = args.get("report_type", "").strip()
    start, end = requested_date_range(args)
    date_from = start.isoformat() if start else ""
    date_to = end.isoformat() if end else ""
    if department and department not in PIO_DEPARTMENTS:
        raise ValueError("Select a valid PIO department.")
    if report_type and report_type not in {"Demand", "Calendar"}:
        raise ValueError("Select a valid PIO type.")
    if department in PIO_DEPARTMENTS:
        clauses.append("department=?")
        params.append(department)
    if report_type in {"Demand", "Calendar"}:
        clauses.append("report_type=?")
        params.append(report_type)
    if date_from:
        clauses.append("report_date>=?")
        params.append(date_from)
    if date_to:
        clauses.append("report_date<=?")
        params.append(date_to)
    query = "SELECT * FROM pio_reports"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY report_date DESC, rowid DESC"
    with db() as connection:
        return [dict(row) for row in connection.execute(query, params)]


def requested_date_range(args):
    period = args.get("period", "").strip()
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    if period in {"7", "15", "30", "60"}:
        return today - timedelta(days=int(period) - 1), today
    if period not in {"", "custom"}:
        raise ValueError("Select a valid report duration.")
    start = date.fromisoformat(args.get("date_from", "")) if args.get("date_from") else None
    end = date.fromisoformat(args.get("date_to", "")) if args.get("date_to") else None
    if period == "custom" and (not start or not end):
        raise ValueError("Choose both dates.")
    if start and end and start > end:
        raise ValueError("Start date must not be after end date.")
    return start, end


@app.errorhandler(ValueError)
def invalid_value(error):
    return jsonify(error="Invalid input or report date range."), 400


def date_in_range(value, start, end):
    if not start and not end:
        return True
    parsed = None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(value, fmt).date()
            break
        except (TypeError, ValueError):
            continue
    if not parsed:
        return False
    return (not start or parsed >= start) and (not end or parsed <= end)


@app.get("/reports/pio-letterhead.pdf")
@login_required
def export_pio_pdf():
    if not dean_required():
        return jsonify(error="Only the Dean can download PDF reports."), 403
    records = filtered_pio_reports(request.args)
    department = request.args.get("department") or "All Departments"
    recipient = request.args.get("recipient", "College Dean").strip() or "College Dean"
    reminder = request.args.get("reminder", "").strip()
    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=16*mm, leftMargin=16*mm, topMargin=15*mm, bottomMargin=15*mm)
    styles = getSampleStyleSheet()
    heading = ParagraphStyle("Letterhead", parent=styles["Title"], alignment=TA_CENTER, textColor=colors.HexColor("#0f2740"), fontSize=18, leading=22)
    story = [Paragraph("COLLEGE ERP MANAGEMENT SYSTEM", heading), Paragraph(f"{escape(department)} PIO REPORT", heading), Spacer(1, 5*mm)]
    story.extend([Paragraph(f"<b>To:</b> {escape(recipient)}", styles["BodyText"]), Paragraph(f"<b>Generated:</b> {datetime.now(ZoneInfo('Asia/Kolkata')).strftime('%d/%m/%Y, %I:%M %p')}", styles["BodyText"])])
    if reminder:
        story.append(Paragraph(f"<b>Reminder:</b> {escape(reminder)}", styles["BodyText"]))
    story.append(Spacer(1, 5*mm))
    data = [["ID", "Department", "Type", "Category", "Title", "Date", "Status"]]
    for item in records:
        data.append([item["id"], item["department"], item["report_type"], item["category"], Paragraph(escape(item["title"]), styles["BodyText"]), item["report_date"], item["status"]])
    if len(data) == 1:
        data.append(["—", department, "—", "—", "No records found for the selected period.", "—", "—"])
    table = Table(data, repeatRows=1, colWidths=[20*mm, 25*mm, 20*mm, 24*mm, 52*mm, 23*mm, 22*mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#0f2740")), ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"), ("FONTSIZE", (0,0), (-1,-1), 8),
        ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#cbd5e1")), ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f8fafc")]), ("PADDING", (0,0), (-1,-1), 5),
    ]))
    story.extend([table, Spacer(1, 10*mm), Paragraph("Authorized by: College Dean", styles["BodyText"])])
    document.build(story)
    filename = f"pio_report_{datetime.now(ZoneInfo('Asia/Kolkata')).strftime('%Y%m%d_%H%M')}.pdf"
    return Response(buffer.getvalue(), mimetype="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-store"})


def csv_safe(value):
    """Prevent spreadsheet formulas from being executed when the CSV is opened."""
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


@app.get("/reports/export.csv")
@login_required
def export_csv():
    if session.get("role") != "Dean":
        return jsonify(error="Only the Dean can download CSV reports."), 403

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["COLLEGE ERP REPORT"])
    writer.writerow(["Generated On", datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d/%m/%Y, %I:%M %p")])
    writer.writerow([])

    start, end = requested_date_range(request.args)
    with db() as connection:
        complaints = [row for row in connection.execute("SELECT * FROM complaints ORDER BY rowid DESC").fetchall() if date_in_range(row["date"], start, end)]
        inventory = [row for row in connection.execute("SELECT * FROM inventory ORDER BY rowid DESC").fetchall() if date_in_range(row["date"], start, end)]

    writer.writerow(["COMPLAINTS"])
    complaint_fields = ["id", "department", "category", "subject", "priority", "status", "date", "description", "remarks", "archive_reason", "archived_at"]
    writer.writerow(["Complaint ID", "Department", "Category", "Subject", "Priority", "Status", "Date", "Description", "Dean Remarks", "Archive Reason", "Archived On"])
    for row in complaints:
        writer.writerow([csv_safe(row[field]) for field in complaint_fields])

    writer.writerow([])
    writer.writerow(["INVENTORY REQUESTS"])
    inventory_fields = ["id", "department", "item", "quantity", "priority", "status", "date", "reason", "remarks", "archive_reason", "archived_at"]
    writer.writerow(["Request ID", "Department", "Item", "Quantity", "Priority", "Status", "Date", "Reason", "Dean Remarks", "Archive Reason", "Archived On"])
    for row in inventory:
        writer.writerow([csv_safe(row[field]) for field in inventory_fields])

    filename = f"college_erp_report_{datetime.now(ZoneInfo('Asia/Kolkata')).strftime('%Y%m%d_%H%M')}.csv"
    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-store"},
    )


@app.get("/reports/download")
@login_required
def download_report():
    if not dean_required():
        return jsonify(error="Only the Dean can download reports."), 403
    dataset = request.args.get("dataset", "complaints")
    output_format = request.args.get("format", "pdf").lower()
    if dataset not in {"complaints", "inventory", "pio"} or output_format not in {"pdf", "csv"}:
        return jsonify(error="Select a valid report and file format."), 400

    if dataset == "pio":
        records = filtered_pio_reports(request.args)
        title = "PIO REPORTS"
        columns = [("id", "Report ID"), ("department", "Department"), ("category", "Category"),
                   ("report_type", "Type"), ("title", "Title"), ("status", "Status"),
                   ("report_date", "Date")]
    else:
        start, end = requested_date_range(request.args)
        with db() as connection:
            records = [dict(row) for row in connection.execute(f"SELECT * FROM {dataset} ORDER BY rowid DESC")]
        records = [row for row in records if date_in_range(row["date"], start, end)]
        if dataset == "complaints":
            title = "COMPLAINT REPORT"
            columns = [("id", "Complaint ID"), ("department", "Department"), ("category", "Category"),
                       ("subject", "Subject"), ("priority", "Priority"), ("status", "Status"), ("date", "Date")]
        else:
            title = "INVENTORY REQUEST REPORT"
            columns = [("id", "Request ID"), ("department", "Department"), ("category", "Category"),
                       ("item", "Item"), ("quantity", "Quantity"), ("priority", "Priority"),
                       ("status", "Status"), ("date", "Date")]

    department = request.args.get("department", "").strip()
    if department:
        if department not in DEPARTMENTS + PIO_DEPARTMENTS:
            raise ValueError("Invalid department")
        records = [row for row in records if row["department"] == department]
    timestamp = datetime.now(ZoneInfo("Asia/Kolkata"))
    base_name = f"{dataset}_report_{timestamp.strftime('%Y%m%d_%H%M')}"
    if output_format == "csv":
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow([f"COLLEGE ERP — {title}"])
        writer.writerow(["Generated On", timestamp.strftime("%d/%m/%Y, %I:%M %p")])
        writer.writerow([])
        writer.writerow([label for _, label in columns])
        for row in records:
            writer.writerow([csv_safe(row.get(field, "")) for field, _ in columns])
        return Response("\ufeff" + output.getvalue(), mimetype="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{base_name}.csv"', "Cache-Control": "no-store"})

    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=12*mm, leftMargin=12*mm, topMargin=14*mm, bottomMargin=14*mm)
    styles = getSampleStyleSheet()
    heading = ParagraphStyle("DownloadHeading", parent=styles["Title"], alignment=TA_CENTER,
                             textColor=colors.HexColor("#0f2740"), fontSize=17, leading=21)
    story = [Paragraph("COLLEGE ERP MANAGEMENT SYSTEM", heading), Paragraph(title, heading), Spacer(1, 4*mm),
             Paragraph(f"Generated: {timestamp.strftime('%d/%m/%Y, %I:%M %p')}", styles["BodyText"]), Spacer(1, 5*mm)]
    table_data = [[label for _, label in columns]]
    for row in records:
        table_data.append([Paragraph(escape(str(row.get(field, "") or "—")), styles["BodyText"]) for field, _ in columns])
    if not records:
        table_data.append([Paragraph("No records found for the selected period.", styles["BodyText"])] + ["—"] * (len(columns) - 1))
    available_width = A4[0] - 24*mm
    table = Table(table_data, repeatRows=1, colWidths=[available_width / len(columns)] * len(columns))
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f2740")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("GRID", (0, 0), (-1, -1), .35, colors.HexColor("#cbd5e1")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.extend([table, Spacer(1, 8*mm), Paragraph("Authorized by: College Dean", styles["BodyText"])])
    document.build(story)
    return Response(buffer.getvalue(), mimetype="application/pdf",
                    headers={"Content-Disposition": f'{"inline" if request.args.get("preview")=="1" else "attachment"}; filename="{base_name}.pdf"', "Cache-Control": "no-store"})


@app.post("/api/complaints")
@login_required
def create_complaint():
    if session.get("role") not in {"Dean", "HOD"}:
        return jsonify(error="You cannot create complaints."), 403
    from college_revision import verify_pin
    with db() as pin_conn:
        if not verify_pin(sys.modules[__name__], pin_conn, request.form.get("pin")):
            return jsonify(error="HOD PIN invalid or temporarily locked."), 403
    try:
        department = session.get("department") or request.form.get("department")
        subject, description = request.form.get("subject", "").strip(), request.form.get("description", "").strip()
        category, priority = request.form.get("category", "Other"), request.form.get("priority", "Medium")
        if department not in DEPARTMENTS or category not in MANAGEMENT_CATEGORIES or not subject or not description or priority not in ALLOWED_PRIORITY:
            return jsonify(error="Complete all required fields."), 400
        attachment = save_pdf(request.files.get("attachment"))
        with db() as connection:
            connection.execute("BEGIN IMMEDIATE")
            item_id = next_id(connection, "complaints", "CMP", 1000)
            connection.execute("INSERT INTO complaints (id,department,category,subject,priority,status,date,description,remarks,attachment,created_by) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                               (item_id, department, category, subject, priority, "Pending",
                                datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d/%m/%Y"), description, "", attachment, session["username"]))
            issue_type = request.form.get("issue_type", "Other").strip()[:100] or "Other"
            connection.execute("UPDATE complaints SET issue_type=? WHERE id=?", (issue_type,item_id))
            notify_related(connection, department, f"New complaint {item_id} submitted by {department}", category, session["username"], "complaints", item_id, "new")
        return jsonify(ok=True, id=item_id, message="Complaint created successfully.")
    except ValueError as error:
        return jsonify(error=str(error)), 400


@app.post("/api/inventory")
@login_required
def create_inventory():
    if session.get("role") not in {"Dean", "HOD"}:
        return jsonify(error="You cannot create inventory requests."), 403
    from college_revision import verify_pin
    with db() as pin_conn:
        if not verify_pin(sys.modules[__name__], pin_conn, request.form.get("pin")):
            return jsonify(error="HOD PIN invalid or temporarily locked."), 403
    try:
        department = session.get("department") or request.form.get("department")
        item, reason = request.form.get("item", "").strip(), request.form.get("reason", "").strip()
        category = request.form.get("category", "Other").strip()
        priority, quantity = request.form.get("priority", "Medium"), int(request.form.get("quantity", "0"))
        if department not in DEPARTMENTS or category not in MANAGEMENT_CATEGORIES or not item or not reason or quantity < 1 or priority not in ALLOWED_PRIORITY:
            return jsonify(error="Complete all required fields."), 400
        from decimal import Decimal
        cost = Decimal(request.form.get("estimated_unit_cost") or "0")
        if not cost.is_finite() or cost < 0 or cost > 100000000 or cost.as_tuple().exponent < -2:
            return jsonify(error="Enter a valid estimated unit cost."), 400
        attachment = save_pdf(request.files.get("attachment"))
        with db() as connection:
            connection.execute("BEGIN IMMEDIATE")
            item_id = next_id(connection, "inventory", "INV", 500)
            connection.execute("INSERT INTO inventory (id,department,category,item,quantity,priority,status,date,reason,remarks,attachment,created_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                               (item_id, department, category, item, quantity, priority, "Pending",
                                datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d/%m/%Y"), reason, "", attachment, session["username"]))
            connection.execute("UPDATE inventory SET estimated_unit_cost=? WHERE id=?", (int(cost*100),item_id))
            notify_related(connection, department, f"New demand {item_id} submitted by {department}", category, session["username"], "inventory", item_id, "new")
        return jsonify(ok=True, id=item_id, message="Demand created successfully.")
    except (ValueError, TypeError, ArithmeticError) as error:
        return jsonify(error=str(error) if str(error) else "Invalid form values."), 400


def validated_pio(data, record):
    department = record["department"]
    category = str(data.get("category", record["category"])).strip()
    report_type = data.get("report_type", record["report_type"])
    title = str(data.get("title", record["title"])).strip()
    details = str(data.get("details", record["details"])).strip()
    report_date = str(data.get("report_date", record["report_date"]))
    reminder_date = str(data.get("reminder_date", record["reminder_date"] or "")).strip()
    recipient = str(data.get("recipient", record["recipient"] or "")).strip()
    if category not in PIO_CATEGORIES[department] or report_type not in {"Demand", "Calendar"} or not title or not details:
        raise ValueError("Complete all required PIO fields with a valid category and type.")
    report_date = date.fromisoformat(report_date).isoformat()
    if reminder_date:
        reminder_date = date.fromisoformat(reminder_date).isoformat()
    return category, report_type, title, details, report_date, reminder_date, recipient


@app.patch("/api/<kind>/<item_id>")
@login_required
def update_record(kind, item_id):
    table = {"complaints": "complaints", "inventory": "inventory", "pio": "pio_reports", "pio-reports": "pio_reports"}.get(kind)
    if not table:
        return jsonify(error="Invalid record type."), 400
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify(error="Invalid record data."), 400
    with db() as connection:
        record = connection.execute(f"SELECT * FROM {table} WHERE id=?", (item_id,)).fetchone()
        if not record:
            return jsonify(error="Record not found."), 404
        if not may_view(record, table) or not may_edit(record):
            return jsonify(error="Only the creator of this entry or the Dean can edit it."), 403
        convert_gujarati_mapping(data,GUJARATI_RECORD_FIELDS["update_record"],record)
        dean = session.get("role") == "Dean"
        wf=connection.execute("SELECT stage FROM work_items WHERE kind=? AND record_id=?",("pio" if table=="pio_reports" else table,item_id)).fetchone()
        if wf and wf["stage"] not in ("Closed","Rejected") and ((dean and data.get("status",record["status"])!=record["status"]) or data.get("category",record["category"])!=record["category"]):
            return jsonify(error="Use the workflow actions to change an active task's status or routing."),409
        try:
            if table == "pio_reports":
                category, report_type, title, details, report_date, reminder_date, recipient = validated_pio(data, record)
                connection.execute("UPDATE pio_reports SET category=?,report_type=?,title=?,details=?,report_date=?,reminder_date=?,recipient=? WHERE id=?", (category, report_type, title, details, report_date, reminder_date, recipient, item_id))
            else:
                category = str(data.get("category", record["category"] or "Other")).strip()
                priority = data.get("priority", record["priority"])
                if category not in MANAGEMENT_CATEGORIES or priority not in ALLOWED_PRIORITY:
                    raise ValueError("Select a valid category and priority.")
                if table == "complaints":
                    subject = str(data.get("subject", record["subject"])).strip()
                    description = str(data.get("description", record["description"])).strip()
                    if not subject or not description:
                        raise ValueError("Subject and description are required.")
                    connection.execute("UPDATE complaints SET subject=?,category=?,priority=?,description=?,issue_type=? WHERE id=?", (subject, category, priority, description, str(data.get("issue_type",record["issue_type"]))[:100], item_id))
                else:
                    item = str(data.get("item", record["item"])).strip()
                    reason = str(data.get("reason", record["reason"])).strip()
                    quantity = int(data.get("quantity", record["quantity"]))
                    if not item or not reason or quantity < 1:
                        raise ValueError("Item, quantity and reason are required.")
                    from decimal import Decimal, InvalidOperation
                    try:
                        cost = Decimal(str(data.get("estimated_unit_cost",record["estimated_unit_cost"]/100)))
                    except InvalidOperation:
                        raise ValueError("Invalid cost.")
                    if not cost.is_finite() or cost < 0 or cost > 100000000 or cost.as_tuple().exponent < -2:
                        raise ValueError("Invalid cost.")
                    connection.execute("UPDATE inventory SET item=?,category=?,quantity=?,priority=?,reason=?,estimated_unit_cost=? WHERE id=?", (item, category, quantity, priority, reason, int(cost*100), item_id))
            status = data.get("status", record["status"]) if dean else record["status"]
            allowed = ALLOWED_STATUS | ({"Scheduled"} if table == "pio_reports" else set())
            if status not in allowed:
                raise ValueError("Invalid status.")
            completed = status in {"Completed", "Resolved"}
            # Editing archived content never silently restores or rewrites its archive history.
            archive = bool(record["archived"]) or completed
            reason = record["archive_reason"] if record["archived"] else ("Completed" if completed else "")
            timestamp = record["archived_at"] if record["archived"] else (datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d/%m/%Y, %I:%M %p") if completed else "")
            if table == "pio_reports":
                connection.execute("UPDATE pio_reports SET status=?,archived=?,archive_reason=?,archived_at=? WHERE id=?", (status, int(archive), reason, timestamp, item_id))
            else:
                remarks = str(data.get("remarks", record["remarks"])).strip() if dean else record["remarks"]
                connection.execute(f"UPDATE {table} SET status=?,remarks=?,archived=?,archive_reason=?,archived_at=? WHERE id=?", (status, remarks, int(archive), reason, timestamp, item_id))
        except (ValueError, TypeError) as error:
            connection.rollback()
            return jsonify(error=str(error)), 400
        event = "completed" if completed and not record["archived"] else ("status" if status != record["status"] else "update")
        notify_related(connection, record["department"], f"{item_id} updated by {session.get('name', session['username'])}", category, session["username"], "pio" if table == "pio_reports" else table, item_id, event)
    return jsonify(ok=True, message="Record updated successfully.")


@app.delete("/api/<kind>/<item_id>")
@login_required
def delete_record(kind, item_id):
    table = {"complaints": "complaints", "inventory": "inventory", "pio": "pio_reports", "pio-reports": "pio_reports"}.get(kind)
    if not table:
        return jsonify(error="Invalid record type."), 400
    with db() as connection:
        record = connection.execute(f"SELECT * FROM {table} WHERE id=?", (item_id,)).fetchone()
        if not record:
            return jsonify(error="Record not found."), 404
        if not may_view(record, table) or not (session.get("role") == "Dean" or record["created_by"] == session.get("username")):
            return jsonify(error="Only the creator of this entry or the Dean can delete it."), 403
        if record["archived"]:
            return jsonify(error="This record is already archived."), 409
        if connection.execute("SELECT 1 FROM work_items WHERE kind=? AND record_id=? AND stage NOT IN ('Closed','Rejected')",("pio" if table=="pio_reports" else table,item_id)).fetchone():
            return jsonify(error="Close or reject the active workflow first."),409
        archived_at = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d/%m/%Y, %I:%M %p")
        connection.execute(f"UPDATE {table} SET archived=1,archive_reason='Deleted',archived_at=? WHERE id=?", (archived_at, item_id))
        notify_related(connection, record["department"], f"{item_id} moved to Archives by {session.get('name', session['username'])}", record["category"], session["username"], "pio" if table == "pio_reports" else table, item_id, "deleted")
    return jsonify(ok=True, message="Record moved to Archives.")


@app.get("/attachments/<path:filename>")
@login_required
def attachment(filename):
    with db() as connection:
        for table in ("complaints", "inventory", "pio_reports"):
            row = connection.execute(f"SELECT * FROM {table} WHERE attachment=?", (filename,)).fetchone()
            if row and may_view(row, table):
                return send_from_directory(UPLOAD_DIR, filename, as_attachment=True, mimetype="application/pdf")
    return jsonify(error="Attachment not available."), 403


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


init_db()
from advanced import register_advanced
register_advanced(sys.modules[__name__])
from college_revision import register_revision
register_revision(sys.modules[__name__])

if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
