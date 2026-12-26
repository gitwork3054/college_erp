"""Role-scoped administration, operations and intelligence workspaces."""
import csv
import difflib
import io
import json
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, date, timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

import pyotp
import qrcode
from flask import Blueprint, jsonify, request, session, send_from_directory, send_file, redirect, url_for, Response
from werkzeug.security import generate_password_hash, check_password_hash

erp = None
bp = Blueprint("advanced", __name__)
KINDS = {"complaints":"complaints","inventory":"inventory","pio":"pio_reports"}
CLOSED = {"Closed","Rejected"}
OPS = {"assets":"erp_assets","stock":"erp_stock","purchases":"erp_purchases","budgets":"erp_budgets","documents":"erp_documents"}
TZ = ZoneInfo("Asia/Kolkata")

class APIError(Exception):
    def __init__(self, message, status=400):
        self.message, self.status = message, status

@bp.errorhandler(APIError)
def api_error(error):
    return jsonify(error=error.message), error.status

@bp.errorhandler(sqlite3.IntegrityError)
def integrity_error(error):
    return jsonify(error="This record already exists or conflicts with an existing record."), 409

def fail(message, status=400):
    raise APIError(message,status)

def guard(module=None, dean=False):
    def decorate(fn):
        @wraps(fn)
        def secured(*args,**kwargs):
            @erp.login_required
            def run():
                required = module or (kwargs.get("module") if fn.__name__ in {"operations","create_operation","export_operations"} else None)
                if required and not erp.permitted(required):
                    fail("This workspace is not available to your account.",403)
                if dean and session["role"]!="Dean":
                    fail("Dean access required.",403)
                return fn(*args,**kwargs)
            return run()
        return secured
    return decorate

@contextmanager
def write():
    with erp.db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        yield conn

def now():
    return datetime.now(TZ).isoformat(timespec="seconds")

def today():
    return datetime.now(TZ).date()

def payload():
    data=request.get_json(silent=True)
    if not isinstance(data,dict):
        fail("Send a valid JSON object.")
    return data

def clean(value, required=True, max_len=4000):
    if not isinstance(value,str):
        fail("Invalid text value.")
    val=value.strip()
    if (required and not val) or len(val)>max_len:
        fail("Complete the required fields using valid lengths.")
    return val

def value(data,key,required=True,max_len=4000):
    return clean(data.get(key,""),required,max_len)

def day(value, required=True):
    if not value and not required:
        return ""
    try:
        return date.fromisoformat(value).isoformat()
    except (ValueError,TypeError):
        fail("Enter a valid date.")

def integer(raw,minimum=0,maximum=10000000):
    if isinstance(raw,bool): fail("Enter a valid number.")
    try:
        n=int(raw)
        if str(n)!=str(raw).strip() and not isinstance(raw,int): fail("Enter a whole number.")
    except (TypeError,ValueError): fail("Enter a whole number.")
    if not minimum<=n<=maximum: fail("Number outside allowed range.")
    return n

def money(raw):
    try:
        n=Decimal(str(raw))*100
        if not n.is_finite() or n!=n.to_integral_value() or n<0 or n>10**12: fail("Enter a valid currency amount (maximum two decimal places).")
        return int(n)
    except (InvalidOperation,ValueError): fail("Enter a valid currency amount.")

def json_dump(x):
    return json.dumps(x,ensure_ascii=False,separators=(",",":"))

def audit(conn,entity,record_id,action,before=None,after=None,actor=None):
    conn.execute("INSERT INTO audit_events(actor,entity,record_id,action,before_json,after_json,created_at) VALUES (?,?,?,?,?,?,?)",
                 (actor or session.get("username","system"),entity,str(record_id),action,json_dump(before) if before is not None else None,json_dump(after) if after is not None else None,now()))

def record(conn,kind,item_id,identity=None):
    table=KINDS.get(kind)
    if not table: fail("Unknown record type.")
    row=conn.execute(f"SELECT * FROM {table} WHERE id=?",(item_id,)).fetchone()
    if not row or not erp.may_view(row,table,identity): fail("Record not available.",404)
    return dict(row)

def scoped_records(conn,identity=None,include_archived=True):
    identity=session if identity is None else identity
    result=[]
    for kind,table in KINDS.items():
        if not erp.permitted(kind,identity): continue
        q=f"SELECT * FROM {table}"+("" if include_archived else " WHERE archived=0")
        for row in conn.execute(q):
            if erp.may_view(row,table,identity):
                r=dict(row);r["kind"]=kind;r["title"]=r.get("subject") or r.get("item") or r.get("title");result.append(r)
    return result

def active_users(conn):
    return erp.all_accounts(conn)

def account_options(conn,kind,r,assignees=False):
    result=[]
    for username,user in active_users(conn).items():
        if erp.may_view(r,KINDS[kind],user) and erp.permitted("workflow",user):
            if assignees and user["role"]!=("PIO" if kind=="pio" else "Management"): continue
            result.append({"username":username,"name":user["name"],"role":user["role"]})
    return result

def workflow_row(conn,kind,item_id):
    row=conn.execute("SELECT * FROM work_items WHERE kind=? AND record_id=?",(kind,item_id)).fetchone()
    return dict(row) if row else {"kind":kind,"record_id":item_id,"stage":"Pending review","assignee":"","due_date":"","updated_at":""}

def actions_for(r,w,identity=None):
    identity=session if identity is None else identity
    role=identity["role"]; username=identity.get("username",session.get("username"))
    if r["archived"] or w["stage"] in CLOSED: return []
    stage=w["stage"]; actions=[]
    if role=="Dean":
        if stage in ("Pending review","Assigned","In progress","Awaiting verification"): actions.extend(["assign","reject"])
    if w["assignee"]==username and role in ("Management","PIO"):
        if stage=="Assigned": actions.append("start")
        if stage in ("Assigned","In progress"): actions.append("submit")
    if stage=="Awaiting verification" and (role=="Dean" or role=="HOD" and identity.get("department")==r["department"]):
        actions.extend(["verify","return"])
    return actions

def transition(conn,kind,item_id,action,data):
    r=record(conn,kind,item_id)
    w=workflow_row(conn,kind,item_id)
    if action not in actions_for(r,w): fail("This action is not permitted at the current workflow stage.",403)
    note=value(data,"note",False,1000)
    stage=w["stage"]; assignee=w["assignee"]; due=w["due_date"]
    if action=="assign":
        assignee=value(data,"assignee",True,80)
        if assignee not in {x["username"] for x in account_options(conn,kind,r,True)}: fail("Select an authorized responsible staff member.",403)
        due=day(data.get("due_date"))
        if due<today().isoformat(): fail("Assignment deadline cannot be in the past.")
        stage="Assigned"
    elif action=="reject": stage="Rejected"
    elif action=="start": stage="In progress"
    elif action=="submit":
        if not note: fail("Add completion evidence or a progress note.")
        stage="Awaiting verification"
    elif action=="verify": stage="Closed"
    elif action=="return":
        if not note: fail("Explain why the work is being returned.")
        stage="In progress"
    status={"Assigned":"Approved","In progress":"Under Review","Awaiting verification":"Received","Closed":"Completed" if kind!="complaints" else "Resolved","Rejected":"Rejected"}[stage]
    conn.execute("INSERT INTO work_items(kind,record_id,stage,assignee,due_date,updated_at) VALUES (?,?,?,?,?,?) ON CONFLICT(kind,record_id) DO UPDATE SET stage=excluded.stage,assignee=excluded.assignee,due_date=excluded.due_date,updated_at=excluded.updated_at",(kind,item_id,stage,assignee,due,now()))
    archived=int(stage=="Closed")
    conn.execute(f"UPDATE {KINDS[kind]} SET status=?,archived=?,archive_reason=?,archived_at=? WHERE id=?",(status,archived,"Completed" if archived else "",now() if archived else "",item_id))
    if note:
        conn.execute("INSERT INTO record_comments(kind,record_id,author,body,created_at) VALUES (?,?,?,?,?)",(kind,item_id,session["username"],note,now()))
    audit(conn,"workflow",item_id,action,w,{"stage":stage,"assignee":assignee,"due_date":due,"kind":kind})
    erp.notify_related(conn,r["department"],f"{item_id}: {stage}",r["category"],session["username"],kind,item_id,"workflow")
    return {"kind":kind,"record_id":item_id,"stage":stage}

@bp.get("/api/advanced/bootstrap")
@guard()
def bootstrap():
    return jsonify(demo_role_login=bool(session.get("demo_role_login")),role=session["role"],username=session["username"],department=session.get("department"),management_category=session.get("management_category"),modules=session["modules"],departments=erp.DEPARTMENTS+erp.PIO_DEPARTMENTS,categories=erp.MANAGEMENT_CATEGORIES)

@bp.get("/api/advanced/work")
@guard("workflow")
def list_work():
    with erp.db() as conn:
        rows=[]
        for r in scoped_records(conn,include_archived=False):
            w=workflow_row(conn,r["kind"],r["id"])
            rows.append({**w,"title":r["title"],"department":r["department"],"category":r["category"],"priority":r.get("priority","Medium"),"status":r["status"],"actions":actions_for(r,w),"overdue":bool(w["due_date"] and w["due_date"]<today().isoformat() and w["stage"] not in CLOSED)})
        return jsonify(rows=rows)

@bp.get("/api/advanced/work/<kind>/<item_id>")
@guard("workflow")
def work_detail(kind,item_id):
    with erp.db() as conn:
        r=record(conn,kind,item_id)
        w=workflow_row(conn,kind,item_id)
        comments=[dict(x) for x in conn.execute("SELECT * FROM record_comments WHERE kind=? AND record_id=? ORDER BY id",(kind,item_id))]
        return jsonify(record=r,work=w,actions=actions_for(r,w),assignees=account_options(conn,kind,r,True) if session["role"]=="Dean" else [],mentions=account_options(conn,kind,r),comments=comments)

@bp.get("/api/advanced/work/export")
@guard("workflow", dean=True)
def export_work():
    keys=request.args.getlist("item")
    if not 1<=len(keys)<=100: fail("Select 1–100 records.")
    stream=io.StringIO();writer=csv.writer(stream)
    writer.writerow(["ID","Type","Title","Department","Category","Stage","Assignee","Deadline"])
    with erp.db() as conn:
        for key in keys:
            kind, sep, rid=key.partition(":")
            if not sep: fail("Invalid selection.")
            r=record(conn,kind,rid);w=workflow_row(conn,kind,rid)
            writer.writerow([erp.csv_safe(x) for x in (rid,kind,r.get("subject") or r.get("item") or r.get("title"),r["department"],r["category"],w["stage"],w["assignee"],w["due_date"])])
    return Response("\ufeff"+stream.getvalue(),mimetype="text/csv",headers={"Content-Disposition":'attachment; filename="selected-work.csv"'})

@bp.post("/api/advanced/work/action")
@guard("workflow")
def change_work():
    data=payload(); items=data.get("items")
    if not isinstance(items,list) or not 1<=len(items)<=100: fail("Select 1–100 records.")
    if any(not isinstance(x,dict) or not isinstance(x.get("kind"),str) or not isinstance(x.get("id"),str) for x in items): fail("Invalid selection.")
    keys={(x["kind"],x["id"]) for x in items}
    if len(keys)!=len(items): fail("Duplicate selection.")
    if session["role"]=="HOD" and data.get("action") in ("verify","return"):
        from college_revision import verify_pin
        with erp.db() as conn:
            allowed=verify_pin(erp,conn,data.get("pin"))
        if not allowed: fail("HOD PIN invalid or temporarily locked.",403)
    with write() as conn:
        result=[transition(conn,x["kind"],x["id"],data.get("action"),data) for x in items]
    return jsonify(ok=True,items=result)

@bp.post("/api/advanced/work/<kind>/<item_id>/comments")
@guard("workflow")
def post_comment(kind,item_id):
    body=clean(request.form.get("body",""),True,4000)
    mentions=request.form.getlist("mention")
    with write() as conn:
        r=record(conn,kind,item_id)
        if r["archived"]: fail("Archived records are read-only for comments.",409)
        allowed={x["username"] for x in account_options(conn,kind,r)}
        if not set(mentions)<=allowed: fail("Mention only people with access.",403)
        attachment=erp.save_pdf(request.files.get("attachment"))
        cid=conn.execute("INSERT INTO record_comments(kind,record_id,author,body,attachment,created_at) VALUES (?,?,?,?,?,?)",(kind,item_id,session["username"],body,attachment,now())).lastrowid
        audit(conn,"comment",item_id,"create",None,{"comment_id":cid,"mentions":mentions})
        for u in set(mentions):
            if u!=session["username"]: erp.add_notification(conn,u,f"You were mentioned on {item_id}",kind,item_id,"mention")
    return jsonify(ok=True,id=cid)

@bp.get("/api/advanced/files/comment/<int:cid>")
@guard("workflow")
def comment_file(cid):
    with erp.db() as conn:
        row=conn.execute("SELECT * FROM record_comments WHERE id=?",(cid,)).fetchone()
        if not row or not row["attachment"]: fail("File not found.",404)
        record(conn,row["kind"],row["record_id"])
        return send_from_directory(erp.UPLOAD_DIR,row["attachment"],as_attachment=True,mimetype="application/pdf")

@bp.get("/api/advanced/accounts")
@guard("governance",dean=True)
def accounts():
    with erp.db() as conn:
        rows=[]
        for r in conn.execute("SELECT * FROM accounts ORDER BY role,username"):
            d=dict(r);d["modules"]=json.loads(d["modules"]) if d["modules"] is not None else sorted(erp.ROLE_MODULES[d["role"]])
            d["password_set"]=bool(conn.execute("SELECT 1 FROM user_passwords WHERE username=?",(d["username"],)).fetchone())
            d["two_factor"]=bool(conn.execute("SELECT 1 FROM account_totp WHERE username=? AND enabled=1",(d["username"],)).fetchone())
            rows.append(d)
        return jsonify(rows=rows,roles={k:sorted(v) for k,v in erp.ROLE_MODULES.items()})

@bp.post("/api/advanced/accounts")
@guard("governance",dean=True)
def account_create():
    data=payload();username=value(data,"username",True,50).lower(); name=value(data,"name",True,120);role=value(data,"role")
    if username == erp.PUBLIC_DEMO_USERNAME or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,49}",username) or role not in {"HOD","PIO","Management"}: fail("Choose a valid username and non-Dean role.")
    department=data.get("department") or None;category=data.get("category") or None
    if role=="HOD" and department not in erp.DEPARTMENTS or role=="PIO" and department not in erp.PIO_DEPARTMENTS or role=="Management" and category not in erp.MANAGEMENT_CATEGORIES: fail("Select a valid role scope.")
    if role=="Management":department=None
    else:category=None
    password=value(data,"password",True,256)
    if len(password)<12: fail("Use at least 12 characters for the initial password.")
    modules=data.get("modules",sorted(erp.ROLE_MODULES[role]))
    if not isinstance(modules,list) or not all(isinstance(x,str) and x in erp.ROLE_MODULES[role] for x in modules): fail("Invalid module permissions.")
    with write() as conn:
        conn.execute("INSERT INTO accounts(username,name,role,department,management_category,modules) VALUES (?,?,?,?,?,?)",(username,name,role,department,category,json_dump(modules)))
        conn.execute("INSERT INTO user_passwords VALUES (?,?)",(username,generate_password_hash(password)))
        audit(conn,"account",username,"create",None,{"role":role,"name":name,"department":department,"category":category,"modules":modules})
    return jsonify(ok=True,username=username)

@bp.patch("/api/advanced/accounts/<username>")
@guard("governance",dean=True)
def account_change(username):
    data=payload()
    with write() as conn:
        old=conn.execute("SELECT * FROM accounts WHERE username=?",(username,)).fetchone()
        if not old: fail("Account not found.",404)
        if old["role"]=="Dean": fail("Dean account can only be managed through the secure hosting console.",403)
        previous=dict(old);active=data.get("active",bool(old["active"])); modules=data.get("modules",json.loads(old["modules"]) if old["modules"] is not None else sorted(erp.ROLE_MODULES[old["role"]]))
        if not isinstance(active,bool) or not isinstance(modules,list) or not all(isinstance(x,str) and x in erp.ROLE_MODULES[old["role"]] for x in modules): fail("Invalid restrictions.")
        name=clean(data.get("name",old["name"]),True,120)
        conn.execute("UPDATE accounts SET name=?,active=?,modules=?,version=version+1 WHERE username=?",(name,int(active),json_dump(modules),username))
        if "password" in data:
            password=value(data,"password",True,256)
            if len(password)<12: fail("Use at least 12 characters.")
            conn.execute("INSERT INTO user_passwords VALUES (?,?) ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash",(username,generate_password_hash(password)))
            conn.execute("DELETE FROM login_attempts WHERE key=?",("user:"+username,))
        if data.get("reset_2fa") is True: conn.execute("DELETE FROM account_totp WHERE username=?",(username,))
        audit(conn,"account",username,"update",previous,{"name":name,"active":active,"modules":modules,"password_reset":"password" in data,"two_factor_reset":data.get("reset_2fa") is True})
    return jsonify(ok=True)

@bp.get("/api/advanced/audit")
@guard("governance",dean=True)
def audit_log():
    query=request.args.get("q","").strip()[:100]
    with erp.db() as conn:
        rows=conn.execute("SELECT * FROM audit_events WHERE actor LIKE ? OR entity LIKE ? OR record_id LIKE ? ORDER BY id DESC LIMIT 200",tuple("%"+query+"%" for _ in range(3)))
        return jsonify(rows=[dict(r) for r in rows])

def verify_login_totp(conn,username,code):
    row=conn.execute("SELECT * FROM account_totp WHERE username=? AND enabled=1",(username,)).fetchone()
    if not row: return True
    if not isinstance(code,str) or not re.fullmatch(r"\d{6}",code): return False
    totp=pyotp.TOTP(row["secret"]); counter=int(datetime.now().timestamp())//30
    for offset in (0,-1,1):
        step=counter+offset
        if step>row["last_step"] and secrets.compare_digest(totp.at(step*30),code):
            conn.execute("UPDATE account_totp SET last_step=? WHERE username=?",(step,username))
            return True
    return False

@bp.get("/api/advanced/2fa")
@guard()
def two_factor_status():
    with erp.db() as conn:
        return jsonify(enabled=bool(conn.execute("SELECT 1 FROM account_totp WHERE username=? AND enabled=1",(session["username"],)).fetchone()))

@bp.post("/api/advanced/2fa/setup")
@guard()
def two_factor_setup():
    data=payload()
    with write() as conn:
        username=session["username"];password=value(data,"password",True,256)
        pw=conn.execute("SELECT password_hash FROM user_passwords WHERE username=?",(username,)).fetchone()
        if not (check_password_hash(pw["password_hash"],password) if pw else erp.DEMO_MODE and username in erp.USERS and secrets.compare_digest(password,erp.DEMO_PASSWORD)): fail("Password verification failed.",403)
        if conn.execute("SELECT 1 FROM account_totp WHERE username=? AND enabled=1",(username,)).fetchone(): fail("Two-factor authentication is already enabled.",409)
        secret=pyotp.random_base32()
        conn.execute("INSERT INTO account_totp(username,secret,enabled,last_step) VALUES (?,?,0,-1) ON CONFLICT(username) DO UPDATE SET secret=excluded.secret,enabled=0,last_step=-1",(username,secret))
        return jsonify(secret=secret,uri=pyotp.TOTP(secret).provisioning_uri(name=username,issuer_name="College ERP"))

@bp.post("/api/advanced/2fa/confirm")
@guard()
def two_factor_confirm():
    data=payload();code=value(data,"code",True,6)
    with write() as conn:
        username=session["username"];row=conn.execute("SELECT * FROM account_totp WHERE username=?",(username,)).fetchone()
        if not row or row["enabled"] or not pyotp.TOTP(row["secret"]).verify(code): fail("Invalid verification code.",403)
        conn.execute("UPDATE account_totp SET enabled=1,last_step=? WHERE username=?",(int(datetime.now().timestamp())//30-1,username))
        conn.execute("UPDATE accounts SET version=version+1 WHERE username=?",(username,))
        audit(conn,"account",username,"2fa_enabled")
    return jsonify(ok=True)

def scope_fields(data,module,conn=None):
    department=value(data,"department",True,40)
    category=value(data,"category",False,40) or "Other"
    if department not in erp.DEPARTMENTS+erp.PIO_DEPARTMENTS or category not in erp.MANAGEMENT_CATEGORIES: fail("Select a valid department and category.")
    candidate={"department":department,"category":category}
    if not operation_scope(candidate,module): fail("Outside your assigned scope.",403)
    return department,category

def operation_scope(r,module,identity=None):
    u=session if identity is None else identity
    if not erp.permitted(module,u): return False
    if u["role"]=="Dean": return True
    if module=="documents" and r["department"]=="All":
        return True
    if u["role"] in ("HOD","PIO"): return r["department"]==u.get("department")
    return r["category"]==u.get("management_category")

def operation_record(conn,module,id):
    table=OPS.get(module)
    if not table: fail("Unknown workspace.")
    r=conn.execute(f"SELECT * FROM {table} WHERE id=?",(id,)).fetchone()
    if not r or not operation_scope(r,module): fail("Record not available.",404)
    return dict(r)

def operational_rows(conn,module,identity=None):
    return [dict(r) for r in conn.execute(f"SELECT * FROM {OPS[module]} ORDER BY rowid DESC") if operation_scope(r,module,identity)]

def can_operate(module):
    role=session["role"]
    return role=="Dean" or role=="Management" or module=="assets" and role=="PIO" or module in ("purchases","documents") and role in ("HOD","PIO")

@bp.get("/api/advanced/ops/<module>")
@guard()
def operations(module):
    if module not in OPS or not erp.permitted(module): fail("Workspace not available.",403)
    with erp.db() as conn:
        rows=operational_rows(conn,module)
        if module=="assets":
            for r in rows:
                r["maintenance"]=[dict(x) for x in conn.execute("SELECT * FROM maintenance_tasks WHERE asset_id=? ORDER BY due_date",(r["id"],))]
                r["history"]=[dict(x) for x in conn.execute("SELECT * FROM maintenance_history WHERE asset_id=? ORDER BY id DESC",(r["id"],))]
        elif module=="stock":
            for r in rows:
                r["low_stock"]=r["quantity"]<=r["minimum"]
        elif module=="purchases":
            for r in rows:
                r["quotes"]=[dict(x) for x in conn.execute("SELECT * FROM purchase_quotes WHERE purchase_id=? ORDER BY id",(r["id"],))]
        elif module=="budgets":
            for r in rows:
                totals=conn.execute("SELECT COALESCE(SUM(CASE WHEN status='Paid' THEN amount ELSE 0 END),0),COALESCE(SUM(CASE WHEN status IN ('Approved','Ordered') THEN amount ELSE 0 END),0) FROM erp_purchases WHERE department=? AND year=?",(r["department"],r["year"])).fetchone()
                r["spent"]=totals[0];r["committed"]=totals[1];r["remaining"]=r["amount"]-r["spent"]-r["committed"]
        return jsonify(rows=rows,can_create=can_operate(module))

@bp.post("/api/advanced/ops/<module>")
@guard()
def create_operation(module):
    if module not in OPS or not erp.permitted(module) or not can_operate(module): fail("You cannot create records in this workspace.",403)
    data=request.form.to_dict() if module=="documents" else payload()
    title=value(data,"title",True,150)
    with write() as conn:
        if module=="documents" and data.get("department")=="All":
            if session["role"]!="Dean": fail("Only the Dean can publish college-wide documents.",403)
            department,category="All","Other"
        else:
            department,category=scope_fields(data,module)
        id={"assets":"AST","stock":"STK","purchases":"PUR","budgets":"BUD","documents":"DOC"}[module]+"-"+uuid4().hex[:10].upper()
        if module=="assets":
            warranty=day(data.get("warranty_end"),False)
            conn.execute("INSERT INTO erp_assets(id,title,department,category,serial,location,warranty_end,state,created_by) VALUES (?,?,?,?,?,?,?,?,?)",(id,title,department,category,value(data,"serial",False,100),value(data,"location",False,150),warranty,"Active",session["username"]))
        elif module=="stock":
            conn.execute("INSERT INTO erp_stock(id,title,department,category,quantity,minimum,unit,created_by) VALUES (?,?,?,?,?,?,?,?)",(id,title,department,category,integer(data.get("quantity",0)),integer(data.get("minimum",0)),value(data,"unit",True,40),session["username"]))
            conn.execute("INSERT INTO stock_movements(stock_id,delta,reason,actor,created_at) VALUES (?,?,?,?,?)",(id,integer(data.get("quantity",0)),"Opening stock",session["username"],now()))
        elif module=="purchases":
            conn.execute("INSERT INTO erp_purchases(id,title,department,category,year,amount,status,notes,created_by) VALUES (?,?,?,?,?,?,?,?,?)",(id,title,department,category,integer(data.get("year"),2000,2100),money(data.get("amount")),"Requested",value(data,"notes",False),session["username"]))
            erp.add_notification(conn,"dean",f"New purchase request {id}", "purchases", id, "purchase")
        elif module=="budgets":
            if session["role"]!="Dean": fail("Only Dean can set budgets.",403)
            year=integer(data.get("year"),2000,2100);amount=money(data.get("amount"))
            existing=conn.execute("SELECT * FROM erp_budgets WHERE department=? AND year=?",(department,year)).fetchone()
            if existing:
                id=existing["id"]
                conn.execute("UPDATE erp_budgets SET title=?,amount=? WHERE id=?",(title,amount,id))
            else:
                conn.execute("INSERT INTO erp_budgets(id,title,department,category,year,amount,created_by) VALUES (?,?,?,?,?,?,?)",(id,title,department,category,year,amount,session["username"]))
        else:
            attachment=erp.save_pdf(request.files.get("attachment"))
            if not attachment: fail("Select a PDF document.")
            conn.execute("INSERT INTO erp_documents(id,title,department,category,attachment,created_by,created_at) VALUES (?,?,?,?,?,?,?)",(id,title,department,category,attachment,session["username"],now()))
        audit(conn,module,id,"save",dict(existing) if module=="budgets" and existing else None,{"title":title,"department":department,"category":category})
    return jsonify(ok=True,id=id)

@bp.patch("/api/advanced/assets/<id>")
@guard("assets")
def update_asset(id):
    if not can_operate("assets"): fail("Read-only asset access.",403)
    data=payload()
    with write() as conn:
        r=operation_record(conn,"assets",id)
        erp.convert_gujarati_mapping(data,erp.GUJARATI_RECORD_FIELDS["advanced.update_asset"],r)
        state=data.get("state",r["state"])
        if state not in ("Active","Under maintenance","Retired"): fail("Invalid asset state.")
        fields={"title":clean(data.get("title",r["title"]),True,150),"serial":clean(data.get("serial",r["serial"]),False,100),"location":clean(data.get("location",r["location"]),False,150),"warranty_end":day(data.get("warranty_end",r["warranty_end"]),False),"state":state}
        conn.execute("UPDATE erp_assets SET title=?,serial=?,location=?,warranty_end=?,state=? WHERE id=?",(*fields.values(),id))
        audit(conn,"assets",id,"update",r,fields)
    return jsonify(ok=True)

@bp.get("/api/advanced/assets/<id>/qr")
@guard("assets")
def asset_qr(id):
    with erp.db() as conn: operation_record(conn,"assets",id)
    img=qrcode.make(url_for("advanced.asset_link",id=id,_external=True))
    buf=io.BytesIO();img.save(buf,format="PNG");buf.seek(0)
    return send_file(buf,mimetype="image/png",download_name=id+".png")

@bp.get("/asset/<id>")
def asset_link(id):
    if not re.fullmatch(r"AST-[A-F0-9]{10}",id): fail("Invalid asset link.",404)
    if not session.get("username"):
        session["pending_asset"]=id
        return redirect(url_for("login"))
    return redirect(url_for("dashboard",asset=id))

@bp.post("/api/advanced/assets/<id>/complaint")
@guard("assets")
def raise_asset_issue(id):
    if not erp.permitted("complaints") or session["role"] not in ("Dean","HOD"): fail("Only Dean or HOD can raise complaints.",403)
    data=payload()
    if session["role"]=="HOD":
        from college_revision import verify_pin
        with erp.db() as conn:
            allowed=verify_pin(erp,conn,data.get("pin"))
        if not allowed: fail("HOD PIN invalid or temporarily locked.",403)
    with write() as conn:
        r=operation_record(conn,"assets",id)
        if r["department"] not in erp.DEPARTMENTS: fail("Use PIO reporting for Civil/Electrical assets.")
        priority=value(data,"priority")
        if priority not in erp.ALLOWED_PRIORITY: fail("Select a priority.")
        subject=value(data,"subject",True,150);description=value(data,"description")
        cid=erp.next_id(conn,"complaints","CMP",1000)
        conn.execute("INSERT INTO complaints(id,department,category,subject,priority,status,date,description,created_by) VALUES (?,?,?,?,?,?,?,?,?)",(cid,r["department"],r["category"],subject,priority,"Pending",today().strftime("%d/%m/%Y"),description,session["username"]))
        conn.execute("INSERT INTO asset_issues VALUES (?,?,?)",(id,cid,now()))
        erp.notify_related(conn,r["department"],f"New asset complaint {cid}",r["category"],session["username"],"complaints",cid,"new")
    return jsonify(ok=True,id=cid)

@bp.post("/api/advanced/assets/<id>/maintenance")
@guard("assets")
def maintenance_create(id):
    if not can_operate("assets"): fail("Read-only asset access.",403)
    data=payload()
    with write() as conn:
        operation_record(conn,"assets",id)
        mid=uuid4().hex
        conn.execute("INSERT INTO maintenance_tasks(id,asset_id,title,due_date,repeat_days,status) VALUES (?,?,?,?,?,?)",(mid,id,value(data,"title",True,150),day(data.get("due_date")),integer(data.get("repeat_days",0),0,3650),"Scheduled"))
        audit(conn,"maintenance",mid,"schedule",None,{"asset_id":id,"due_date":data["due_date"]})
    return jsonify(ok=True,id=mid)

@bp.post("/api/advanced/maintenance/<id>/complete")
@guard("assets")
def maintenance_complete(id):
    if not can_operate("assets"): fail("Read-only asset access.",403)
    data=payload()
    with write() as conn:
        r=conn.execute("SELECT * FROM maintenance_tasks WHERE id=?",(id,)).fetchone()
        if not r: fail("Task not available.",404)
        operation_record(conn,"assets",r["asset_id"])
        if r["status"]!="Scheduled": fail("Task is already complete.",409)
        notes=value(data,"notes",True,1000)
        conn.execute("INSERT INTO maintenance_history(asset_id,task_id,scheduled_for,completed_at,notes,actor) VALUES (?,?,?,?,?,?)",(r["asset_id"],id,r["due_date"],now(),notes,session["username"]))
        if r["repeat_days"]:
            next_date=max(today(),date.fromisoformat(r["due_date"]))+timedelta(days=r["repeat_days"])
            conn.execute("UPDATE maintenance_tasks SET due_date=? WHERE id=?",(next_date.isoformat(),id))
        else: conn.execute("UPDATE maintenance_tasks SET status='Completed' WHERE id=?",(id,))
        audit(conn,"maintenance",id,"complete",dict(r),{"notes":notes})
    return jsonify(ok=True)

@bp.post("/api/advanced/stock/<id>/movement")
@guard("stock")
def stock_movement(id):
    if not can_operate("stock"): fail("Only authorized stock managers can record movements.",403)
    data=payload()
    delta=integer(data.get("delta"),-10000000,10000000)
    if delta==0: fail("Enter a nonzero quantity.")
    reason=value(data,"reason",True,500)
    with write() as conn:
        r=operation_record(conn,"stock",id)
        new=r["quantity"]+delta
        if new<0 or new>10000000: fail("Movement would create invalid stock.",409)
        conn.execute("UPDATE erp_stock SET quantity=? WHERE id=?",(new,id))
        conn.execute("INSERT INTO stock_movements(stock_id,delta,reason,actor,created_at) VALUES (?,?,?,?,?)",(id,delta,reason,session["username"],now()))
        audit(conn,"stock",id,"movement",r,{"quantity":new,"delta":delta,"reason":reason})
    return jsonify(ok=True,quantity=new)

@bp.get("/api/advanced/stock/<id>/movements")
@guard("stock")
def stock_movements(id):
    with erp.db() as conn:
        operation_record(conn,"stock",id)
        return jsonify(rows=[dict(r) for r in conn.execute("SELECT * FROM stock_movements WHERE stock_id=? ORDER BY id DESC",(id,))])

@bp.post("/api/advanced/purchases/<id>/quote")
@guard("purchases")
def purchase_quote(id):
    if session["role"] not in ("Dean","Management"): fail("Only procurement management can add vendor quotations.",403)
    data=payload()
    with write() as conn:
        r=operation_record(conn,"purchases",id)
        if r["status"]!="Requested": fail("Quotations cannot change after approval.",409)
        amount=money(data.get("amount"))
        if not amount: fail("Quotation amount must be positive.")
        qid=conn.execute("INSERT INTO purchase_quotes(purchase_id,vendor,amount,notes,created_by) VALUES (?,?,?,?,?)",(id,value(data,"vendor",True,150),amount,value(data,"notes",False,1000),session["username"])).lastrowid
        audit(conn,"purchases",id,"quote",None,{"quote_id":qid,"amount":amount})
    return jsonify(ok=True,id=qid)

@bp.post("/api/advanced/purchases/<id>/action")
@guard("purchases")
def purchase_action(id):
    data=payload(); action=data.get("action")
    with write() as conn:
        r=operation_record(conn,"purchases",id);role=session["role"]
        allowed={"Requested":{"approve","reject"} if role=="Dean" else set(),"Approved":{"order"} if role in ("Dean","Management") else set(),"Ordered":{"pay"} if role=="Dean" else set()}
        if action not in allowed.get(r["status"],set()): fail("Unauthorized purchase transition.",403)
        amount=r["amount"]
        if action=="approve":
            q=conn.execute("SELECT * FROM purchase_quotes WHERE purchase_id=? AND id=?",(id,data.get("quote_id"))).fetchone()
            if not q: fail("Select an existing vendor quotation.")
            amount=q["amount"]
            budget=conn.execute("SELECT amount FROM erp_budgets WHERE department=? AND year=?",(r["department"],r["year"])).fetchone()
            used=conn.execute("SELECT COALESCE(SUM(amount),0) FROM erp_purchases WHERE department=? AND year=? AND status IN ('Approved','Ordered','Paid') AND id!=?",(r["department"],r["year"],id)).fetchone()[0]
            if not budget or used+amount>budget["amount"]: fail("Budget missing or insufficient; update department budget first.",409)
            conn.execute("UPDATE erp_purchases SET quote_id=? WHERE id=?",(q["id"],id))
        status={"approve":"Approved","reject":"Rejected","order":"Ordered","pay":"Paid"}[action]
        conn.execute("UPDATE erp_purchases SET status=?,amount=? WHERE id=?",(status,amount,id))
        audit(conn,"purchases",id,action,r,{"status":status,"amount":amount})
    return jsonify(ok=True,status=status)

@bp.get("/api/advanced/documents/<id>/download")
@guard("documents")
def document_file(id):
    with erp.db() as conn:
        r=operation_record(conn,"documents",id)
        return send_from_directory(erp.UPLOAD_DIR,r["attachment"],as_attachment=True,mimetype="application/pdf")

@bp.get("/api/advanced/ops/<module>/export")
@guard(dean=True)
def export_operations(module):
    if module not in OPS or not erp.permitted(module): fail("Invalid export.")
    with erp.db() as conn:
        rows=operational_rows(conn,module)
    stream=io.StringIO(); writer=csv.writer(stream)
    if rows:
        fields=[key for key in rows[0] if key not in ("attachment",)]
        writer.writerow(fields)
        writer.writerows([[erp.csv_safe(r[k]) for k in fields] for r in rows])
    else: writer.writerow(["No records"])
    return Response("\ufeff"+stream.getvalue(),mimetype="text/csv",headers={"Content-Disposition":f'attachment; filename="{module}.csv"'})

@bp.get("/api/advanced/search")
@guard("search")
def search():
    q=request.args.get("q","").strip().casefold()[:160]
    if len(q)<2: return jsonify(rows=[])
    with erp.db() as conn:
        hits=[]
        for x in scoped_records(conn):
            if q in " ".join(str(x.get(k,"")) for k in ("id","title","department","category","description","reason","details")).casefold():
                hits.append({"module":"workflow","kind":x["kind"],"id":x["id"],"title":x["title"],"department":x["department"]})
        for module in OPS:
            if not erp.permitted(module): continue
            for x in operational_rows(conn,module):
                if q in " ".join(str(x.get(k,"")) for k in ("id","title","department","category","serial","location","notes")).casefold():
                    hits.append({"module":module,"id":x["id"],"title":x["title"],"department":x["department"]})
        return jsonify(rows=hits[:100])

def smart_summary(conn,identity=None):
    identity=session if identity is None else identity
    rows=scoped_records(conn,identity)
    active=[r for r in rows if not r["archived"] and r["status"] not in ("Resolved","Completed","Rejected")]
    resolved=[r for r in rows if r["status"] in ("Resolved","Completed") and r["archive_reason"]!="Deleted"]
    overdue=[r for r in active if (w:=workflow_row(conn,r["kind"],r["id"]))["due_date"] and w["due_date"]<today().isoformat() and w["stage"] not in CLOSED]
    dep={}
    for r in rows:
        if r["archive_reason"]=="Deleted":continue
        x=dep.setdefault(r["department"],{"total":0,"resolved":0});x["total"]+=1;x["resolved"]+=int(r["status"] in ("Resolved","Completed"))
    low=[{"id":r["id"],"title":r["title"],"quantity":r["quantity"],"minimum":r["minimum"],"suggested":max(1,2*r["minimum"]-r["quantity"])} for r in operational_rows(conn,"stock",identity) if r["quantity"]<=r["minimum"]] if erp.permitted("stock",identity) else []
    risks=[]; upcoming=[]
    if erp.permitted("assets",identity):
        for a in operational_rows(conn,"assets",identity):
            cutoff=(today()-timedelta(days=90)).isoformat()
            count=conn.execute("SELECT COUNT(*) FROM asset_issues WHERE asset_id=? AND created_at>=?",(a["id"],cutoff)).fetchone()[0]
            if count>=2:risks.append({"id":a["id"],"title":a["title"],"issues":count,"reason":"Two or more linked issues in the past 90 days; inspect equipment."})
            for task in conn.execute("SELECT * FROM maintenance_tasks WHERE asset_id=? AND status='Scheduled' AND due_date<=?",(a["id"],(today()+timedelta(days=14)).isoformat())):
                upcoming.append({"title":a["title"]+" — "+task["title"],"date":task["due_date"]})
    return {"active":len(active),"resolved":len(resolved),"pending_approval":sum(workflow_row(conn,r["kind"],r["id"])["stage"]=="Pending review" for r in active),"overdue":len(overdue),"departments":dep,"low_stock":low,"maintenance_risks":risks,"upcoming":sorted(upcoming,key=lambda x:x["date"]),"as_of":now()}

@bp.get("/api/advanced/insights")
@guard("insights")
def insights():
    with erp.db() as conn:return jsonify(smart_summary(conn))

@bp.post("/api/advanced/suggest")
@guard("insights")
def suggest():
    data=payload(); subject=value(data,"subject",True,150);description=value(data,"description",False)
    text=(subject+" "+description).casefold()
    rules={"IT":["computer","network","internet","printer","software","wifi","wi-fi","projector"],"Infrastructure":["roof","building","water","pipe","leak","floor"],"Safety":["fire","hazard","injury","unsafe","shock","emergency"],"Equipment":["machine","equipment","microscope","device","apparatus"],"Maintenance":["repair","broken","service","maintenance","fan"]}
    category=max(rules,key=lambda k:sum(word in text for word in rules[k]))
    if not any(word in text for word in rules[category]):category="Other"
    priority="Urgent" if any(x in text for x in ("fire","emergency","injury","shock","gas leak")) else "High" if any(x in text for x in ("unsafe","not working","failure","broken","urgent")) else "Medium"
    with erp.db() as conn:
        duplicates=[]
        for r in scoped_records(conn,include_archived=False):
            if r["kind"]!="complaints":continue
            score=difflib.SequenceMatcher(None,subject.casefold(),r["title"].casefold()).ratio()
            if score>=0.65:duplicates.append({"id":r["id"],"title":r["title"],"similarity":round(score*100)})
        return jsonify(category=category,priority=priority,duplicates=sorted(duplicates,key=lambda x:-x["similarity"])[:5],method="Keyword rules and text similarity; confirm before submitting.")

@bp.post("/api/advanced/assistant")
@guard("insights")
def assistant():
    q=value(payload(),"question",True,500).casefold()
    with erp.db() as conn:
        s=smart_summary(conn)
        if any(x in q for x in ("stock","inventory","replenish")):
            answer=("; ".join(f'{r["title"]}: {r["quantity"]} available, suggested replenishment {r["suggested"]}' for r in s["low_stock"]) or "No low-stock items visible in your scope.") if erp.permitted("stock") else "Stock access is not enabled for your account."
        elif any(x in q for x in ("maintenance","equipment","asset")):
            answer="; ".join(x["reason"]+" "+x["title"] for x in s["maintenance_risks"]) or "No recurring-issue warning in your accessible assets."
        elif "overdue" in q or "deadline" in q:answer=f'{s["overdue"]} active records have passed their assigned deadline.'
        elif any(x in q for x in ("resolved","completed","status","pending","summary","report","complaint","approval")):
            answer=f'{s["active"]} active records, {s["pending_approval"]} awaiting approval, {s["overdue"]} overdue, and {s["resolved"]} resolved or completed within your authorized scope.'
        else:answer="I can summarize your authorized records, overdue tasks, approvals, stock alerts and maintenance warnings. Ask about one of those topics."
        return jsonify(answer=answer,method="Local rules and live scoped data; not a generative AI service.")

def run_advanced_jobs():
    if erp is None:return
    current=today().isoformat()
    with write() as conn:
        for task in conn.execute("SELECT * FROM work_items WHERE due_date!='' AND due_date<? AND stage NOT IN ('Closed','Rejected')",(current,)).fetchall():
            r=conn.execute(f"SELECT * FROM {KINDS[task['kind']]} WHERE id=? AND archived=0",(task["record_id"],)).fetchone()
            if not r:continue
            key="overdue:"+task["kind"]+":"+task["record_id"]+":"+task["due_date"]+":"+current
            if conn.execute("INSERT OR IGNORE INTO job_events VALUES (?,?)",(key,now())).rowcount:
                erp.notify_related(conn,r["department"],f"Overdue task {task['record_id']}",r["category"],"",task["kind"],task["record_id"],"escalation")
        for task in conn.execute("SELECT m.*,a.department,a.category,a.title AS asset_title FROM maintenance_tasks m JOIN erp_assets a ON a.id=m.asset_id WHERE m.status='Scheduled' AND m.due_date<=?",(current,)).fetchall():
            key="maintenance:"+task["id"]+":"+task["due_date"]
            if conn.execute("INSERT OR IGNORE INTO job_events VALUES (?,?)",(key,now())).rowcount:
                for u,identity in active_users(conn).items():
                    if operation_scope(task,"assets",identity):erp.add_notification(conn,u,f"Maintenance due: {task['asset_title']} — {task['title']}","assets",task["asset_id"],"reminder")
        for item in conn.execute("SELECT * FROM erp_stock WHERE quantity<=minimum").fetchall():
            key="stock:"+item["id"]+":"+current
            if conn.execute("INSERT OR IGNORE INTO job_events VALUES (?,?)",(key,now())).rowcount:
                for u,identity in active_users(conn).items():
                    if operation_scope(item,"stock",identity):erp.add_notification(conn,u,f"Low stock: {item['title']}","stock",item["id"],"stock")
        week=today().strftime("%G-W%V")
        if today().weekday()==0 and conn.execute("INSERT OR IGNORE INTO job_events VALUES (?,?)",("weekly:"+week,now())).rowcount:
            dean=erp.get_account("dean",conn)
            if dean:
                s=smart_summary(conn,dean)
                erp.add_notification(conn,"dean",f"Weekly campus summary: {s['active']} active, {s['pending_approval']} pending review, {s['overdue']} overdue, {s['resolved']} resolved.",event_type="weekly")

@bp.get("/manifest.webmanifest")
def manifest():
    response = jsonify(name="College ERP",short_name="College ERP",start_url="/",scope="/",display="standalone",background_color="#f7f9fc",theme_color="#164a9f",icons=[{"src":"/static/pwa-192.png","sizes":"192x192","type":"image/png"},{"src":"/static/pwa-512.png","sizes":"512x512","type":"image/png","purpose":"any maskable"}])
    response.mimetype="application/manifest+json"
    return response

@bp.get("/service-worker.js")
def worker():
    return send_from_directory(erp.BASE_DIR/"static","service-worker.js",mimetype="application/javascript",max_age=0)

def register_advanced(core):
    global erp
    erp=core
    with erp.db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS work_items (kind TEXT NOT NULL,record_id TEXT NOT NULL,stage TEXT NOT NULL,assignee TEXT NOT NULL DEFAULT '',due_date TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL,PRIMARY KEY(kind,record_id));
        CREATE TABLE IF NOT EXISTS record_comments (id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,record_id TEXT NOT NULL,author TEXT NOT NULL,body TEXT NOT NULL,attachment TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS audit_events (id INTEGER PRIMARY KEY AUTOINCREMENT,actor TEXT NOT NULL,entity TEXT NOT NULL,record_id TEXT NOT NULL,action TEXT NOT NULL,before_json TEXT,after_json TEXT,created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS account_totp (username TEXT PRIMARY KEY,secret TEXT NOT NULL,enabled INTEGER NOT NULL DEFAULT 0,last_step INTEGER NOT NULL DEFAULT -1);
        CREATE TABLE IF NOT EXISTS erp_assets (id TEXT PRIMARY KEY,title TEXT NOT NULL,department TEXT NOT NULL,category TEXT NOT NULL,serial TEXT,location TEXT,warranty_end TEXT,state TEXT NOT NULL,created_by TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS asset_issues (asset_id TEXT NOT NULL,complaint_id TEXT NOT NULL UNIQUE,created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS maintenance_tasks (id TEXT PRIMARY KEY,asset_id TEXT NOT NULL,title TEXT NOT NULL,due_date TEXT NOT NULL,repeat_days INTEGER NOT NULL,status TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS maintenance_history (id INTEGER PRIMARY KEY AUTOINCREMENT,asset_id TEXT NOT NULL,task_id TEXT NOT NULL,scheduled_for TEXT NOT NULL,completed_at TEXT NOT NULL,notes TEXT NOT NULL,actor TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS erp_stock (id TEXT PRIMARY KEY,title TEXT NOT NULL,department TEXT NOT NULL,category TEXT NOT NULL,quantity INTEGER NOT NULL CHECK(quantity>=0),minimum INTEGER NOT NULL,unit TEXT NOT NULL,created_by TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS stock_movements (id INTEGER PRIMARY KEY AUTOINCREMENT,stock_id TEXT NOT NULL,delta INTEGER NOT NULL,reason TEXT NOT NULL,actor TEXT NOT NULL,created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS erp_purchases (id TEXT PRIMARY KEY,title TEXT NOT NULL,department TEXT NOT NULL,category TEXT NOT NULL,year INTEGER NOT NULL,amount INTEGER NOT NULL,status TEXT NOT NULL,notes TEXT NOT NULL,created_by TEXT NOT NULL,quote_id INTEGER);
        CREATE TABLE IF NOT EXISTS purchase_quotes (id INTEGER PRIMARY KEY AUTOINCREMENT,purchase_id TEXT NOT NULL,vendor TEXT NOT NULL,amount INTEGER NOT NULL,notes TEXT NOT NULL,created_by TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS erp_budgets (id TEXT PRIMARY KEY,title TEXT NOT NULL,department TEXT NOT NULL,category TEXT NOT NULL,year INTEGER NOT NULL,amount INTEGER NOT NULL,created_by TEXT NOT NULL,UNIQUE(department,year));
        CREATE TABLE IF NOT EXISTS erp_documents (id TEXT PRIMARY KEY,title TEXT NOT NULL,department TEXT NOT NULL,category TEXT NOT NULL,attachment TEXT NOT NULL,created_by TEXT NOT NULL,created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS job_events (key TEXT PRIMARY KEY,created_at TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS audit_record_idx ON audit_events(entity,record_id);
        CREATE INDEX IF NOT EXISTS record_comments_idx ON record_comments(kind,record_id);
        """)
        for kind,table in KINDS.items():
            cols=[r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
            def obj(prefix):return "json_object("+",".join(f"'{col}',{prefix}.{col}" for col in cols)+")"
            conn.executescript(f"""
            DROP TRIGGER IF EXISTS audit_{table}_insert;
            DROP TRIGGER IF EXISTS audit_{table}_update;
            CREATE TRIGGER IF NOT EXISTS audit_{table}_insert AFTER INSERT ON {table} BEGIN
            INSERT INTO audit_events(actor,entity,record_id,action,after_json,created_at) VALUES(erp_actor(),'{kind}',NEW.id,'create',{obj('NEW')},datetime('now','+5 hours','+30 minutes')); END;
            CREATE TRIGGER IF NOT EXISTS audit_{table}_update AFTER UPDATE ON {table} WHEN {obj('OLD')} != {obj('NEW')} BEGIN
            INSERT INTO audit_events(actor,entity,record_id,action,before_json,after_json,created_at) VALUES(erp_actor(),'{kind}',NEW.id,CASE WHEN OLD.archived=0 AND NEW.archived=1 THEN 'archive' ELSE 'update' END,{obj('OLD')},{obj('NEW')},datetime('now','+5 hours','+30 minutes')); END;
            """)
    erp.app.register_blueprint(bp)
