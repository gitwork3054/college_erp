"""College operational revisions. Internal route and role identifiers stay compatible."""
import json
import re
import time
import secrets
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from flask import request, session, jsonify, render_template
from werkzeug.security import generate_password_hash, check_password_hash

TABLES = {"complaints":"complaints", "inventory":"inventory", "pio":"pio_reports"}
FIELDS = {
 "complaints": {"department","subject","category","issue_type","priority","description"},
 "inventory": {"department","category","item","quantity","estimated_unit_cost","priority","reason"},
 "pio": {"department","category","report_type","title","details","report_date","reminder_date","recipient"},
}
TZ = ZoneInfo("Asia/Kolkata")

def verify_pin(core, conn, pin):
    """If a HOD has configured a PIN, require it for dispatch and receipt."""
    if session.get("role") != "HOD":
        return True
    username = session["username"]
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
    row = conn.execute("SELECT pin_hash, failures, locked_until FROM hod_pins WHERE username=?", (username,)).fetchone()
    if not row:
        return True
    now = int(time.time())
    if row["locked_until"] > now:
        return False
    if isinstance(pin,str) and re.fullmatch(r"\d{6}",pin) and check_password_hash(row["pin_hash"],pin):
        conn.execute("UPDATE hod_pins SET failures=0,locked_until=0 WHERE username=?",(username,))
        return True
    failures = (0 if row["locked_until"] else row["failures"]) + 1
    conn.execute("UPDATE hod_pins SET failures=?,locked_until=? WHERE username=?",(failures,now+900 if failures>=5 else 0,username))
    return False

def register_revision(core):
    app=core.app
    from advanced import audit
    with core.db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS college_drafts(username TEXT NOT NULL,kind TEXT NOT NULL,fields TEXT NOT NULL,PRIMARY KEY(username,kind));
        CREATE TABLE IF NOT EXISTS hod_pins(username TEXT PRIMARY KEY,pin_hash TEXT NOT NULL,failures INTEGER NOT NULL DEFAULT 0,locked_until INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS condemnations(id INTEGER PRIMARY KEY AUTOINCREMENT,department TEXT NOT NULL,item TEXT NOT NULL,quantity INTEGER NOT NULL,description TEXT NOT NULL,category TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'Pending',created_by TEXT NOT NULL,date TEXT NOT NULL);
        """)

    def allowed_create(kind):
        return kind in TABLES and core.permitted(kind) and session["role"] in ({"Dean","PIO"} if kind=="pio" else {"Dean","HOD"})

    @app.route("/api/college/drafts/<kind>", methods=["GET","PUT","DELETE"])
    @core.login_required
    def college_draft(kind):
        if not allowed_create(kind):
            return jsonify(error="Draft access denied."),403
        with core.db() as conn:
            key=(session["username"],kind)
            if request.method=="GET":
                row=conn.execute("SELECT fields FROM college_drafts WHERE username=? AND kind=?",key).fetchone()
                return jsonify(fields=json.loads(row["fields"]) if row else {})
            if request.method=="DELETE":
                conn.execute("DELETE FROM college_drafts WHERE username=? AND kind=?",key)
            else:
                data=request.get_json(silent=True)
                if not isinstance(data,dict) or any(k not in FIELDS[kind] or not isinstance(v,str) or len(v)>4000 for k,v in data.items()):
                    return jsonify(error="Invalid draft fields."),400
                if session.get("department"):
                    data["department"]=session["department"]
                conn.execute("INSERT INTO college_drafts VALUES (?,?,?) ON CONFLICT(username,kind) DO UPDATE SET fields=excluded.fields",(*key,json.dumps(data)))
        return jsonify(ok=True)

    @app.route("/api/college/pin",methods=["GET","POST"])
    @core.login_required
    def college_pin():
        if session["role"]!="HOD":
            return jsonify(error="HOD access required."),403
        with core.db() as conn:
            username=session["username"]
            existing=conn.execute("SELECT 1 FROM hod_pins WHERE username=?",(username,)).fetchone()
            if request.method=="GET":
                return jsonify(configured=bool(existing))
            data=request.get_json(silent=True) or {}
            if not isinstance(data,dict):
                return jsonify(error="Invalid input."),400
            pin=data.get("pin")
            if not isinstance(pin,str) or not re.fullmatch(r"\d{6}",pin):
                return jsonify(error="Choose a six-digit PIN."),400
            password=data.get("password","")
            row=conn.execute("SELECT password_hash FROM user_passwords WHERE username=?",(username,)).fetchone()
            if not isinstance(password,str) or not (check_password_hash(row["password_hash"],password) if row else core.DEMO_MODE and secrets.compare_digest(password,core.DEMO_PASSWORD)):
                return jsonify(error="Current account password required."),403
            if existing and not verify_pin(core,conn,data.get("old_pin")):
                return jsonify(error="Current PIN invalid or temporarily locked."),403
            conn.execute("INSERT INTO hod_pins(username,pin_hash) VALUES (?,?) ON CONFLICT(username) DO UPDATE SET pin_hash=excluded.pin_hash,failures=0,locked_until=0",(username,generate_password_hash(pin)))
            audit(conn,"account",username,"hod_pin_configured")
        return jsonify(ok=True)

    # Record-specific logs, not the global administrative audit trail.
    @app.get("/api/college/logs/<kind>/<item_id>")
    @core.login_required
    def college_logs(kind,item_id):
        if kind not in TABLES:
            return jsonify(error="Invalid record type."),400
        with core.db() as conn:
            record=conn.execute(f"SELECT * FROM {TABLES[kind]} WHERE id=?",(item_id,)).fetchone()
            if not record or not core.may_view(record,TABLES[kind]):
                return jsonify(error="Record not available."),404
            rows=conn.execute("SELECT actor,action,created_at FROM audit_events WHERE record_id=? AND entity IN (?, 'workflow', 'comment') ORDER BY id DESC LIMIT 100",(item_id,kind)).fetchall()
        return jsonify(rows=[dict(r) for r in rows])

    @app.route("/api/college/condemnations",methods=["GET","POST"])
    @core.login_required
    def college_condemnations():
        if session["role"] not in {"Dean","HOD"} or not core.permitted("inventory"):
            return jsonify(error="Access denied."),403
        with core.db() as conn:
            if request.method=="GET":
                rows=conn.execute("SELECT * FROM condemnations ORDER BY id DESC").fetchall()
                return jsonify(rows=[dict(r) for r in rows if session["role"]=="Dean" or r["department"]==session["department"]])
            data=request.get_json(silent=True) or {}
            if not isinstance(data,dict): return jsonify(error="Invalid input."),400
            dep=session.get("department") or data.get("department")
            item=str(data.get("item","")).strip()
            desc=str(data.get("description","")).strip()
            try: qty=int(data.get("quantity",0))
            except (ValueError,TypeError): qty=0
            if dep not in core.DEPARTMENTS or not item or len(item)>200 or not desc or len(desc)>4000 or not 1<=qty<=1000000:
                return jsonify(error="Complete item, quantity, department and description."),400
            if not verify_pin(core,conn,data.get("pin")):
                return jsonify(error="PIN invalid or temporarily locked."),403
            cur=conn.execute("INSERT INTO condemnations(department,item,quantity,description,category,created_by,date) VALUES (?,?,?,?,?,?,?)",(dep,item,qty,desc,"Equipment",session["username"],datetime.now(TZ).date().isoformat()))
            audit(conn,"condemnation",str(cur.lastrowid),"create")
        return jsonify(ok=True,id=cur.lastrowid)

    @app.patch("/api/college/condemnations/<int:item_id>")
    @core.login_required
    def college_condemnation_review(item_id):
        if session["role"]!="Dean":
            return jsonify(error="Dean access required."),403
        data=request.get_json(silent=True) or {}
        if not isinstance(data,dict) or data.get("status") not in ("Approved","Rejected"):
            return jsonify(error="Select a valid decision."),400
        with core.db() as conn:
            cur=conn.execute("UPDATE condemnations SET status=? WHERE id=? AND status='Pending'",(data["status"],item_id))
            if not cur.rowcount: return jsonify(error="Pending entry not found."),404
            audit(conn,"condemnation",str(item_id),data["status"].lower())
        return jsonify(ok=True)

    @app.get("/reports/college")
    @core.login_required
    def college_print():
        kind=request.args.get("dataset","complaints")
        layout=request.args.get("layout","letterhead")
        item_id=request.args.get("id","")
        dep=request.args.get("department","")
        if layout not in ("letterhead","blank","stationery") or dep and dep not in core.DEPARTMENTS+core.PIO_DEPARTMENTS:
            return jsonify(error="Invalid report format or department."),400
        start,end=core.requested_date_range(request.args)
        if kind=="condemnations":
            if session["role"] not in ("Dean","HOD") or not core.permitted("inventory"):
                return jsonify(error="Access denied."),403
            with core.db() as conn:
                records=[dict(r) for r in conn.execute("SELECT * FROM condemnations ORDER BY id DESC") if session["role"]=="Dean" or r["department"]==session["department"]]
            columns=[("department","Department"),("item","Item"),("quantity","Quantity"),("description","Description"),("status","Status"),("date","Date")]
            title="Condemnation Report"
        elif kind in TABLES and core.permitted(kind):
            table=TABLES[kind]
            with core.db() as conn:
                records=[dict(r) for r in conn.execute(f"SELECT * FROM {table} ORDER BY rowid DESC") if core.may_view(r,table)]
            if kind=="complaints":
                title="Complaint" if item_id else "Complaint Report"
                columns=[("department","Department"),("subject","Subject"),("category","Category"),("issue_type","Issue type"),("description","Description"),("date","Date"),("status","Status")]
            elif kind=="inventory":
                title="New Demand" if item_id else "Demand Report"
                for row in records:
                    row["unit_cost"]=f'{row["estimated_unit_cost"]/100:,.2f}'
                    row["total"]=f'{row["estimated_unit_cost"]*row["quantity"]/100:,.2f}'
                columns=[("department","Department"),("item","Item"),("quantity","Quantity"),("unit_cost","Unit estimate (INR)"),("total","Total estimate (INR)"),("reason","Description"),("date","Date"),("status","Status")]
            else:
                title="PIU Report"
                columns=[("department","Subject"),("category","Category"),("report_type","Type"),("title","Title"),("details","Description"),("report_date","Date"),("status","Status")]
        else:
            return jsonify(error="Report not available."),403
        records=[r for r in records if (not dep or r["department"]==dep) and (not item_id or str(r["id"])==item_id) and core.date_in_range(r.get("date",r.get("report_date")),start,end)]
        if item_id and not records: return jsonify(error="Record not available."),404
        return render_template("college_print.html",records=records,columns=columns,title=title,layout=layout,kind=kind,single=bool(item_id),start=start,end=end)
