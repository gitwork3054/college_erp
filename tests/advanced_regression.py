"""Isolated permission, workflow and operations regression suite."""
import os, sys, tempfile, io, secrets
from datetime import timedelta
from pathlib import Path
from flask.testing import FlaskClient
from reportlab.pdfgen import canvas
import pyotp
sys.path.insert(0,os.getcwd())
tmp=tempfile.TemporaryDirectory()
os.environ.update(DATABASE_PATH=tmp.name+'/test.sqlite',UPLOAD_DIR=tmp.name+'/uploads',SECRET_KEY=secrets.token_hex(32),ERP_DEMO_MODE='1',ERP_DEMO_PASSWORD=secrets.token_urlsafe(24))
import app as a
import advanced as adv

class Client(FlaskClient):
    def open(self,*args,**kwargs):
        if kwargs.get('method','GET').upper() in ('POST','PATCH','DELETE','PUT'):
            with self.session_transaction() as s:
                s.setdefault('csrf','advanced-test-token');token=s['csrf']
            kwargs['headers']={**kwargs.get('headers',{}),'X-CSRF-Token':token}
        return super().open(*args,**kwargs)
a.app.test_client_class=Client
results=[]
def check(name,condition):
    results.append(bool(condition))
    print(('PASS' if condition else 'FAIL')+' | '+name,flush=True)
def status(name,r,code=200):
    check(name,r.status_code==code)
    if r.status_code!=code: print('  ',r.status_code,r.get_data(as_text=True)[:400],flush=True)
    return r.json or {}
def login(username,password=None,otp=''):
    c=a.app.test_client()
    r=c.post('/',data={'username':username,'password':password or os.environ['ERP_DEMO_PASSWORD'],'otp':otp})
    return c,r
def p(c,path,body,code=200,name=None):
    return status(name or path,c.post('/api/advanced'+path,json=body),code)
def g(c,path,code=200,name=None):
    return status(name or path,c.get('/api/advanced'+path),code)
clients={}
for name,user in a.USERS.items():
    c,r=login(name);clients[name]=c
    check(name+' login',r.status_code==302)
    b=g(c,'/bootstrap',name=name+' workspace bootstrap')
    check(name+' exact role permissions',set(b['modules'])==a.ROLE_MODULES[user['role']])
    g(c,'/accounts',200 if user['role']=='Dean' else 403,name+' governance scope')
    for mod in adv.OPS:
        g(c,'/ops/'+mod,200 if mod in a.ROLE_MODULES[user['role']] else 403,name+' '+mod+' scope')
d,h,other,m,wrong,pio=[clients[n] for n in ('dean','hod_anatomy','hod_physiology','manager_it','manager_equipment','pio_civil')]
def complaint(c,title):
    status('create '+title,c.post('/api/complaints',data={'department':'Anatomy','subject':title,'description':'Printer broken','category':'IT','priority':'High'}))
    with a.db() as db:return db.execute('SELECT id FROM complaints WHERE subject=?',(title,)).fetchone()[0]
cid=complaint(h,'Printer failure')
cid2=complaint(other,'Network failure')
path='/work/complaints/'+cid
for name,c,code in [('Dean',d,200),('HOD',h,200),('other HOD',other,404),('assigned category manager',m,200),('wrong category',wrong,404),('PIO',pio,404)]:
    g(c,path,code,name+' work record scope')
due=(adv.today()+timedelta(days=3)).isoformat()
def action(c,act,code=200,items=None,**extra):
    return p(c,'/work/action',{'items':items or [{'kind':'complaints','id':cid}],'action':act,**extra},code,act+' '+str(code))
action(h,'assign',403,assignee='manager_it',due_date=due)
action(d,'assign',403,assignee='manager_equipment',due_date=due)
action(d,'assign',assignee='manager_it',due_date=due)
action(wrong,'start',404)
action(m,'start')
action(m,'submit',400)
action(m,'submit',note='Repaired and verified power')
action(other,'verify',404)
action(h,'return',note='Please retest')
action(m,'submit',note='Retested')
action(h,'verify')
check('Archived verified work',g(d,path)['record']['archived']==1)
action(d,'start',403)
cid=cid2
action(d,'assign',assignee='manager_it',due_date=due)
status('Legacy direct status override denied',d.patch('/api/complaints/'+cid,json={'status':'Resolved'}),409)
action(m,'start',404,items=[{'kind':'complaints','id':cid},{'kind':'complaints','id':'unknown'}])
check('Bulk transition rollback',g(d,'/work/complaints/'+cid)['work']['stage']=='Assigned')
export=d.get('/api/advanced/work/export?item=complaints:'+cid)
check('Dean selected CSV export',export.status_code==200 and cid.encode() in export.data)
check('Manager export denied',m.get('/api/advanced/work/export?item=complaints:'+cid).status_code==403)
buf=io.BytesIO();pdf=canvas.Canvas(buf);pdf.drawString(10,10,'Test evidence');pdf.save();pdfdata=buf.getvalue()
path='/work/complaints/'+cid
comment=status('Scoped comment and PDF',other.post('/api/advanced'+path+'/comments',data={'body':'Evidence','mention':'manager_it','attachment':(io.BytesIO(pdfdata),'evidence.pdf')}))['id']
check('Comment file allowed',m.get('/api/advanced/files/comment/'+str(comment)).data==pdfdata)
check('Comment file denied outside scope',h.get('/api/advanced/files/comment/'+str(comment)).status_code==404)
status('Out-of-scope mention denied',other.post('/api/advanced'+path+'/comments',data={'body':'Invalid','mention':'hod_anatomy'}),403)
scope={'department':'Anatomy','category':'IT'}
asset=p(d,'/ops/assets',{'title':'Lab printer','serial':'S01',**scope})['id']
check('HOD can see asset',any(x['id']==asset for x in g(h,'/ops/assets')['rows']))
check('Other HOD cannot see asset',not any(x['id']==asset for x in g(other,'/ops/assets')['rows']))
check('QR is PNG',h.get('/api/advanced/assets/'+asset+'/qr').data.startswith(b'\x89PNG'))
check('QR scope denial',other.get('/api/advanced/assets/'+asset+'/qr').status_code==404)
p(h,'/ops/assets',{'title':'Unauthorized',**scope},403)
p(h,'/assets/'+asset+'/complaint',{'subject':'Printer issue','description':'Broken','priority':'High'})
p(h,'/assets/'+asset+'/complaint',{'subject':'Printer issue again','description':'Broken again','priority':'High'})
mid=p(m,'/assets/'+asset+'/maintenance',{'title':'Check printer','due_date':adv.today().isoformat(),'repeat_days':30})['id']
p(wrong,'/maintenance/'+mid+'/complete',{'notes':'Unauthorized'},404)
adv.run_advanced_jobs()
adv.run_advanced_jobs()
with a.db() as db:check('Maintenance reminder deduplicated',db.execute("SELECT COUNT(*) FROM job_events WHERE key LIKE 'maintenance:%'").fetchone()[0]==1)
p(m,'/maintenance/'+mid+'/complete',{'notes':'Cleaned'})
item=g(d,'/ops/assets')['rows'][0]
check('Recurring maintenance advances date',item['maintenance'][0]['due_date']>adv.today().isoformat() and len(item['history'])==1)
stock=p(m,'/ops/stock',{'title':'Toner','quantity':8,'minimum':4,'unit':'pcs',**scope})['id']
p(h,'/stock/'+stock+'/movement',{'delta':-2,'reason':'Use'},403)
p(wrong,'/stock/'+stock+'/movement',{'delta':-2,'reason':'Use'},404)
p(m,'/stock/'+stock+'/movement',{'delta':-10,'reason':'Invalid'},409)
check('Stock consumption recorded',p(m,'/stock/'+stock+'/movement',{'delta':-5,'reason':'Use'})['quantity']==3)
check('Stock movement history',len(g(m,'/stock/'+stock+'/movements')['rows'])==2)
year=adv.today().year
pur=p(h,'/ops/purchases',{'title':'New toner','amount':'1000','year':year,**scope})['id']
p(h,'/purchases/'+pur+'/quote',{'vendor':'Vendor','amount':'1000'},403)
q=p(m,'/purchases/'+pur+'/quote',{'vendor':'Vendor','amount':'900'})['id']
p(m,'/purchases/'+pur+'/action',{'action':'approve','quote_id':q},403)
p(d,'/purchases/'+pur+'/action',{'action':'approve','quote_id':q},409)
p(h,'/ops/budgets',{'title':'Anatomy budget','year':year,'amount':'2000',**scope},403)
p(d,'/ops/budgets',{'title':'Anatomy budget','year':year,'amount':'2000',**scope})
p(d,'/purchases/'+pur+'/action',{'action':'approve','quote_id':q})
p(m,'/purchases/'+pur+'/action',{'action':'order'})
p(m,'/purchases/'+pur+'/action',{'action':'pay'},403)
p(d,'/purchases/'+pur+'/action',{'action':'pay'})
check('Budget reconciliation',g(h,'/ops/budgets')['rows'][0]['remaining']==110000)
doc=status('Department document',h.post('/api/advanced/ops/documents',data={'title':'Private circular',**scope,'attachment':(io.BytesIO(pdfdata),'circular.pdf')}))['id']
check('Document download exact bytes',h.get('/api/advanced/documents/'+doc+'/download').data==pdfdata)
check('Document scope denial',other.get('/api/advanced/documents/'+doc+'/download').status_code==404)
check('Search excludes private document',doc not in str(g(other,'/search?q=Private')))
check('Dean search includes document',doc in str(g(d,'/search?q=Private')))
check('Scoped risk and low stock',len(g(h,'/insights')['maintenance_risks'])==1 and len(g(h,'/insights')['low_stock'])==1)
check('Other department does not see asset warnings',not g(other,'/insights')['maintenance_risks'])
check('Category suggestion',p(h,'/suggest',{'subject':'Printer failure','description':'not working'})['category']=='IT')
check('Scoped assistant',stock not in str(p(other,'/assistant',{'question':'stock'})))
check('Audit includes transitions',any(x['entity']=='workflow' for x in g(d,'/audit')['rows']))
name='new_hod'
new_password=secrets.token_urlsafe(24)
p(d,'/accounts',{'username':name,'name':'New HOD','role':'HOD','department':'Anatomy','password':new_password,'modules':['documents','search']})
new,r=login(name,new_password)
check('Dynamic account login',r.status_code==302)
g(new,'/work',403)
g(new,'/ops/documents')
g(new,'/ops/assets',403)
status('Cannot broaden role permissions',d.patch('/api/advanced/accounts/'+name,json={'modules':['governance']}),400)
status('Disable account',d.patch('/api/advanced/accounts/'+name,json={'active':False}))
g(new,'/bootstrap',401)
status('Protected Dean account',d.patch('/api/advanced/accounts/dean',json={'active':False}),403)
secret=p(h,'/2fa/setup',{'password':os.environ['ERP_DEMO_PASSWORD']})['secret']
p(h,'/2fa/confirm',{'code':pyotp.TOTP(secret).now()})
g(h,'/bootstrap',401)
locked,r=login('hod_anatomy');check('OTP required',r.status_code==200)
code=pyotp.TOTP(secret).now();valid,r=login('hod_anatomy',otp=code);check('Valid OTP login',r.status_code==302)
repeat,r=login('hod_anatomy',otp=code);check('OTP replay denied',r.status_code==200)
check('Manifest and service worker',d.get('/manifest.webmanifest').status_code==200 and d.get('/service-worker.js').status_code==200)
print('TOTAL',len(results),'PASS',sum(results),'FAIL',len(results)-sum(results))
sys.exit(0 if all(results) else 1)
