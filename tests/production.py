"""Run in a clean process. Tests production settings without contacting external providers."""
import io
import secrets
import os
import sys
import sqlite3
import tempfile
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name)
os.environ.update(ERP_DEMO_MODE="0", SECRET_KEY=secrets.token_hex(32), ERP_DEMO_PASSWORD=secrets.token_urlsafe(24), DATABASE_PATH=str(root/"db.sqlite"), UPLOAD_DIR=str(root/"uploads"), AUTO_BACKUP_DIR=str(root/"backups"))
import app as a
from reportlab.pdfgen import canvas

results = []
def check(name, condition):
    results.append(bool(condition))
    print(("PASS" if condition else "FAIL") + " | " + name)
def login(client, username, password):
    client.get("/", base_url="https://localhost")
    with client.session_transaction(base_url="https://localhost") as sess:
        token = sess["csrf"]
    return client.post("/", base_url="https://localhost", data={"username": username, "password": password, "csrf_token":token})
def req(client, method, path, **kwargs):
    with client.session_transaction(base_url="https://localhost") as sess:
        token = sess["csrf"]
    return client.open(path, method=method, base_url="https://localhost", headers={"X-CSRF-Token":token}, **kwargs)

with a.db() as db:
    check("Production does not seed demo complaints/inventory/PIO", all(db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]==0 for table in ("complaints","inventory","pio_reports")))
c = a.app.test_client()
check("Demo autofill hidden", b"DEMO ACCESS" not in c.get("/",base_url="https://localhost").data)
check("Default demo password refused", login(c,"dean",os.environ["ERP_DEMO_PASSWORD"]).status_code==200)
runner = a.app.test_cli_runner()
passwords = {u:secrets.token_urlsafe(24) for u in ("dean","hod_anatomy","pio_civil","manager_other")}
rotated_password=secrets.token_urlsafe(24)
for username in ("dean","hod_anatomy","pio_civil","manager_other"):
    r = runner.invoke(args=["set-password",username],input=(passwords[username]+"\n")*2)
    check("Password provisioned "+username, r.exit_code==0)
check("Individual production login",login(c,"dean",passwords["dean"]).status_code==302)
with c.session_transaction(base_url="https://localhost") as sess:
    check("No password in session", "password" not in sess and "password_hash" not in sess)
check("Secure cookie enabled",a.app.config["SESSION_COOKIE_SECURE"])
check("Unauthenticated API denied",a.app.test_client().get("/api/notifications",base_url="https://localhost").status_code==401)
check("Missing CSRF rejected",c.post("/api/notifications/read",base_url="https://localhost").status_code==403)
check("Bad CSRF rejected",c.post("/api/notifications/read",base_url="https://localhost",headers={"X-CSRF-Token":"no"}).status_code==403)
h=a.app.test_client();p=a.app.test_client();m=a.app.test_client()
for client,user in ((h,"hod_anatomy"),(p,"pio_civil"),(m,"manager_other")):
    check("Production account "+user,login(client,user,passwords[user]).status_code==302)
buf=io.BytesIO(); pdf=canvas.Canvas(buf);pdf.drawString(20,20,"Test PDF");pdf.save()
r=req(h,"POST","/api/complaints",data={"subject":"Other request","category":"Other","description":"Testing","attachment":(io.BytesIO(buf.getvalue()),"test.pdf")})
check("Create production record with PDF",r.status_code==200)
with a.db() as db:
    row=dict(db.execute("SELECT * FROM complaints").fetchone())
check("General Management receives Other notification",any(n["record_id"]==row["id"] for n in req(m,"GET","/api/notifications").json["notifications"]))
check("General Management may open own category attachment",req(m,"GET","/attachments/"+row["attachment"]).status_code==200)
check("PIO cannot access HOD PDF",req(p,"GET","/attachments/"+row["attachment"]).status_code==403)
check("PIO cannot open HOD record by ID",req(p,"GET","/api/records/complaints/"+row["id"]).status_code==404)
check("Invalid report date range rejected",req(c,"GET","/reports/download?dataset=complaints&format=csv&date_from=bad").status_code==400)
check("Reversed report date range rejected",req(c,"GET","/reports/download?dataset=pio&format=csv&date_from=2026-12-24&date_to=2026-12-01").status_code==400)
check("Complete complaint", req(c,"PATCH","/api/complaints/"+row["id"],json={"status":"Resolved"}).status_code==200)
check("Resolution analytics includes archived completion",b"100%" in req(c,"GET","/dashboard").data)
today=datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
check("Save notification preferences",req(c,"POST","/api/notification-settings",json={"email":"dean@example.test","mobile":"+919000000000","in_app":True,"email_enabled":True,"sms_enabled":True}).status_code==200)
check("PIO scheduled reminder created",req(p,"POST","/api/pio-reports",data={"category":"Pipe","title":"Reminder test","details":"Test","report_date":today,"reminder_date":today}).status_code==200)
a.schedule_due_reminders();a.schedule_due_reminders()
notes=req(c,"GET","/api/notifications").json["notifications"]
check("Reminder emitted exactly once",sum(n["event_type"]=="reminder" for n in notes)==1)
check("Account settings isolation",req(m,"GET","/api/notification-settings").json["email"]=="")
with a.db() as db:
    check("Email and SMS queued",set(r[0] for r in db.execute("SELECT DISTINCT channel FROM notification_outbox"))=={"email","sms"})
with patch.object(a,"delivery_configured",return_value=True),patch.object(a,"send_external") as sender:
    a.process_outbox();a.process_outbox()
    check("External queue delivered once per event to mocked providers",sender.call_count==4)
with a.db() as db:
    check("Queue acknowledgements persisted",db.execute("SELECT COUNT(*) FROM notification_outbox WHERE delivered_at IS NULL").fetchone()[0]==0)
target=a.backup_snapshot(root/"backups")
with sqlite3.connect(target/"college_erp.db") as restored:
    check("Backup database integrity",restored.execute("PRAGMA integrity_check").fetchone()[0]=="ok")
    check("Backup includes actual record",restored.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]==1)
check("Backup includes exact attachment",(target/"uploads"/row["attachment"]).read_bytes()==buf.getvalue())
a.backup_if_due();check("Daily backup idempotent",len(list((root/"backups").glob("erp-backup-*")))==1)
r=runner.invoke(args=["set-password","dean"],input=(rotated_password+"\n")*2)
check("Password rotation succeeds",r.exit_code==0)
check("Password rotation invalidates existing session",c.get("/dashboard",base_url="https://localhost").status_code==302)
check("Rotated password works",login(c,"dean",rotated_password).status_code==302)
blocked=a.app.test_client()
for _ in range(10): login(blocked,"manager_safety","wrong")
check("Repeated invalid logins throttled",login(blocked,"manager_safety","wrong").status_code==429)
print(f"TOTAL {len(results)} PASS {sum(results)} FAIL {len(results)-sum(results)}")
if not all(results): sys.exit(1)
