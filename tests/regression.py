import os,sys,tempfile,io,json,re,secrets
from pathlib import Path
from datetime import date
from html.parser import HTMLParser
sys.path.insert(0,os.getcwd())
d=tempfile.TemporaryDirectory()
os.environ.update(DATABASE_PATH=d.name+'/test.sqlite',UPLOAD_DIR=d.name+'/uploads',SECRET_KEY=secrets.token_hex(32),ERP_DEMO_MODE='1',ERP_DEMO_PASSWORD=secrets.token_urlsafe(24))
import app as a
from reportlab.pdfgen import canvas
from pypdf import PdfReader
from flask.testing import FlaskClient
class CsrfClient(FlaskClient):
 def open(self,*args,**kwargs):
  method=kwargs.get('method','GET').upper()
  if method in ('POST','PATCH','DELETE','PUT'):
   with self.session_transaction() as sess:
    if 'csrf' not in sess: sess['csrf']='regression-token'
    csrf=sess['csrf']
   kwargs['headers']={**dict(kwargs.get('headers') or {}),'X-CSRF-Token':csrf}
  return super().open(*args,**kwargs)
a.app.test_client_class=CsrfClient
class Parse(HTMLParser):
 def __init__(self,html): super().__init__();self.records=[]; self.nav=[]; self.feed(html)
 def handle_starttag(self,tag,attrs):
  x=dict(attrs)
  if 'data-record' in x:self.records.append(json.loads(x['data-record']))
  if tag=='button' and 'nav' in x.get('class','').split():self.nav.append(x.get('data-page'))
def check(name,ok,detail=''):
 print(('PASS' if ok else 'FAIL')+' | '+name+' | '+str(detail)); results.append(bool(ok))
results=[]
def records(c): return Parse(c.get('/dashboard').get_data(as_text=True))
def row(table,title,field):
 with a.db() as db:return dict(db.execute(f'SELECT * FROM {table} WHERE {field}=?',(title,)).fetchone())
def post(c,url,**data):return c.post(url,data=data)
def patch(c,kind,id,**data):return c.patch('/api/'+kind+'/'+id,json=data)
def feed(c):return c.get('/api/notifications').json['notifications']
users={u:a.app.test_client() for u in a.USERS}; guest=a.app.test_client()
check('Anonymous dashboard denied',guest.get('/dashboard').status_code==302)
check('Bad credential denied',guest.post('/',data={'username':'dean','password':'wrong'}).status_code==200 and guest.get('/dashboard').status_code==302)
check('Health',guest.get('/health').json=={'status':'ok'})
for u,c in users.items():
 user=a.USERS[u]; r=c.post('/',data={'username':u,'password':os.environ['ERP_DEMO_PASSWORD']}); p=records(c)
 check(u+' login & dashboard',r.status_code==302 and c.get('/dashboard').status_code==200)
 expected={'overview','reports','settings','notifications','archives','advanced'}
 if user['role']!='PIO':expected|={'complaints','inventory'}
 if user['role'] in ('Dean','PIO'):expected.add('pio-reports')
 if user['role']=='Dean':expected.add('departments')
 check(u+' navigation',set(p.nav)==expected,p.nav)
 rs=p.records
 if user['role']=='HOD':check(u+' department scope',all(x.get('department')==user['department'] for x in rs),len(rs))
 if user['role']=='PIO':check(u+' PIO scope',all(x.get('department')==user['department'] for x in rs),len(rs))
 if user['role']=='Management':check(u+' category scope',all(x.get('category')==user['management_category'] for x in rs),len(rs))
 if user['role']!='Dean':
  for route in ('/reports/download?dataset=pio&format=pdf','/reports/export.csv','/reports/pio-letterhead.pdf'):
   check(u+' blocked '+route,c.get(route).status_code==403)
 for endpoint,allowed in [('complaints',user['role'] in ('Dean','HOD')),('inventory',user['role'] in ('Dean','HOD')),('pio-reports',user['role'] in ('Dean','PIO'))]:
  if not allowed:check(u+' forbidden create '+endpoint,post(c,'/api/'+endpoint).status_code==403)
dean=users['dean']; hod=users['hod_anatomy']; other=users['hod_physiology']; manager=users['manager_it']; civil=users['pio_civil']; elec=users['pio_electrical']
b=io.BytesIO(); pdf=canvas.Canvas(b);pdf.drawString(20,20,'Audit PDF');pdf.save(); data=b.getvalue()
r=post(hod,'/api/complaints',department='Physiology',subject='Audit complaint',description='Testing',category='IT',priority='High',attachment=(io.BytesIO(data),'audit.pdf'))
check('HOD complaint + PDF creation',r.status_code==200,r.json)
cmp=row('complaints','Audit complaint','subject'); cid=cmp['id']; att=cmp['attachment']
check('HOD cannot impersonate department',cmp['department']=='Anatomy')
for u,expect in [('dean',True),('hod_anatomy',True),('hod_physiology',False),('manager_it',True),('manager_equipment',False),('pio_civil',False)]:
 p=records(users[u]); check(u+' complaint visibility',any(x.get('id')==cid for x in p.records)==expect)
 check(u+' attachment permission',users[u].get('/attachments/'+att).status_code==(200 if expect else 403),users[u].get('/attachments/'+att).status_code)
check('Anonymous attachment denied',guest.get('/attachments/'+att).status_code==302)
for u,expected in [('dean',True),('manager_it',True),('hod_anatomy',False),('hod_physiology',False),('manager_equipment',False)]:
 check(u+' create notification routing',any(n['record_id']==cid for n in feed(users[u]))==expected)
check('HOD creator edit',patch(hod,'complaints',cid,subject='Audit complaint edited',status='Approved',remarks='forbidden').status_code==200)
cmp=row('complaints','Audit complaint edited','subject')
check('HOD cannot alter status or dean remarks',cmp['status']=='Pending' and cmp['remarks']=='')
for c,label in [(other,'Other HOD'),(manager,'Management'),(civil,'PIO')]:
 check(label+' cannot edit complaint',patch(c,'complaints',cid,subject='Forbidden').status_code==403)
 check(label+' cannot delete complaint',c.delete('/api/complaints/'+cid).status_code==403)
check('Dean status/remarks',patch(dean,'complaints',cid,status='Received',remarks='Audit remark').status_code==200)
check('Dean completion archives',patch(dean,'complaints',cid,status='Resolved').status_code==200 and row('complaints','Audit complaint edited','subject')['archived']==1)
check('HOD archived content edit',patch(hod,'complaints',cid,subject='Audit archived').status_code==200 and row('complaints','Audit archived','subject')['archived']==1)
check('Other HOD archived edit blocked',patch(other,'complaints',cid,subject='Forbidden').status_code==403)
check('Archived delete blocked',hod.delete('/api/complaints/'+cid).status_code==409)
check('Inventory creation',post(hod,'/api/inventory',item='Audit inventory',reason='Testing',quantity='3',category='Equipment',priority='Medium').status_code==200)
inv=row('inventory','Audit inventory','item'); iid=inv['id']
check('Inventory edit',patch(hod,'inventory',iid,quantity=4).status_code==200 and row('inventory','Audit inventory','item')['quantity']==4)
check('Inventory unauthorized edit',patch(other,'inventory',iid,quantity=12).status_code==403)
check('Inventory Dean approves',patch(dean,'inventory',iid,status='Approved').status_code==200)
check('Inventory archive by creator',hod.delete('/api/inventory/'+iid).status_code==200 and row('inventory','Audit inventory','item')['archive_reason']=='Deleted')
check('Inventory zero quantity rejected',post(hod,'/api/inventory',item='Bad',reason='Bad',quantity='0',category='Equipment').status_code==400)
check('Invalid complaint category rejected',post(hod,'/api/complaints',subject='Bad category',description='Bad',category='INVALID').status_code==400)
check('Non-PDF extension rejected',post(hod,'/api/complaints',subject='Bad file',description='Bad',attachment=(io.BytesIO(b'hello'),'bad.txt')).status_code==400)
check('Fake PDF file content rejected',post(hod,'/api/complaints',subject='Fake PDF',description='Bad',attachment=(io.BytesIO(b'not pdf'),'fake.pdf')).status_code==400)
for c,dep,cat,typ in [(civil,'Civil','Pipe','Demand'),(elec,'Electrical','Fan','Calendar')]:
 r=post(c,'/api/pio-reports',department='Wrong',category=cat,report_type=typ,title='Audit '+dep,details='Test',report_date=date.today().isoformat())
 check(dep+' PIO create',r.status_code==200,r.json); p=row('pio_reports','Audit '+dep,'title'); pid=p['id']
 check(dep+' PIO department & initial status',p['department']==dep and p['status']==('Pending' if typ=='Demand' else 'Scheduled'))
 check(dep+' PIO creator edits',patch(c,'pio',pid,title='Audit '+dep+' edited').status_code==200)
 check(dep+' other PIO denied',patch(elec if c==civil else civil,'pio',pid,title='Forbidden').status_code==403)
 check(dep+' Dean can complete',patch(dean,'pio',pid,status='Completed').status_code==200)
 check(dep+' archived PIO edit',patch(c,'pio',pid,details='Edited archived').status_code==200)
check('PIO invalid date rejected',post(civil,'/api/pio-reports',category='Pipe',title='Invalid date',details='Test',report_date='INVALID').status_code==400)
for dataset in ['complaints','inventory','pio']:
 for fmt in ['pdf','csv']:
  for period in ['15','30','60','custom']:
   r=dean.get(f'/reports/download?dataset={dataset}&format={fmt}&period={period}&date_from=2020-01-01&date_to=2030-01-01')
   valid=r.status_code==200 and (r.data.startswith(b'%PDF') if fmt=='pdf' else 'text/csv' in r.content_type)
   if fmt=='pdf' and valid:
    try: valid=len(PdfReader(io.BytesIO(r.data)).pages)>0
    except:valid=False
   check(f'Export {dataset} {fmt} {period}',valid,r.status_code)
for route in ['/reports/export.csv','/reports/pio-letterhead.pdf']:
 check('Dean '+route,dean.get(route).status_code==200)
check('Mark notifications read',dean.post('/api/notifications/read').status_code==200 and dean.get('/api/notifications').json['unread']==0)
check('Notification preferences save',hod.post('/api/notification-settings',json={'email':'audit@example.com','in_app':False}).status_code==200)
post(dean,'/api/complaints',department='Anatomy',subject='After opt-out',description='Test',category='IT')
check('In-app opt-out respected',not any('New complaint' in n['message'] and n['is_read']==0 for n in feed(hod)))
check('Logout removes session',hod.get('/logout').status_code==302 and hod.get('/dashboard').status_code==302)
print('TOTAL',len(results),'PASS',sum(results),'FAIL',len(results)-sum(results))
if not all(results): sys.exit(1)
