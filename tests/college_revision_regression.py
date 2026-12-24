import os,sys,tempfile,secrets,io
from datetime import date
sys.path.insert(0,os.getcwd())
tmp=tempfile.TemporaryDirectory()
os.environ.update(DATABASE_PATH=tmp.name+'/test.db',UPLOAD_DIR=tmp.name+'/uploads',SECRET_KEY=secrets.token_hex(32),ERP_DEMO_MODE='1',ERP_DEMO_PASSWORD=secrets.token_urlsafe(24))
import app as a
from reportlab.pdfgen import canvas
from flask.testing import FlaskClient
class Client(FlaskClient):
    def open(self,*args,**kwargs):
        if kwargs.get('method','GET').upper() in ('POST','PATCH','DELETE','PUT'):
            with self.session_transaction() as ss:
                ss.setdefault('csrf',secrets.token_urlsafe(20))
                token=ss['csrf']
            kwargs['headers']={**kwargs.get('headers',{}),'X-CSRF-Token':token}
        return super().open(*args,**kwargs)
a.app.test_client_class=Client
checks=0
def check(name,ok):
    global checks
    assert ok,name
    checks+=1
    print('PASS',name)
def login(username,password=None):
    c=a.app.test_client();r=c.post('/',data={'username':username,'password':password or a.DEMO_PASSWORD});assert r.status_code==302;return c
dean,hod,other,civil,electrical,manager=map(login,['dean','hod_anatomy','hod_physiology','pio_civil','pio_electrical','manager_it'])
dep='Accounts';pw=secrets.token_urlsafe(24)
r=dean.post('/api/advanced/accounts',json={'username':'accounts_test','name':'Accounts test','role':'HOD','department':dep,'password':pw})
check('Create additional department account',r.status_code==200)
accounts=login('accounts_test',pw)
check('New department dashboard',accounts.get('/dashboard').status_code==200)
check('HOD can edit legacy own-department complaint',hod.patch('/api/complaints/CMP-1001',json={'description':'Updated by department'}).status_code==200)
check('Cross department edit denied',other.patch('/api/complaints/CMP-1001',json={'description':'Denied'}).status_code==403)
check('Non-creator deletion denied',hod.delete('/api/complaints/CMP-1001').status_code==403)
draft={'subject':'Private draft','description':'Test only','department':'Physiology'}
check('Save private draft',hod.put('/api/college/drafts/complaints',json=draft).status_code==200)
check('Draft scope pinned to HOD department',hod.get('/api/college/drafts/complaints').json['fields']['department']=='Anatomy')
check('Other HOD draft isolated',other.get('/api/college/drafts/complaints').json['fields']=={})
check('Draft module denied',civil.put('/api/college/drafts/complaints',json=draft).status_code==403)
check('Draft delete',hod.delete('/api/college/drafts/complaints').status_code==200)
pin=str(secrets.randbelow(900000)+100000)
check('PIN configure',hod.post('/api/college/pin',json={'password':a.DEMO_PASSWORD,'pin':pin}).status_code==200)
check('PIN endpoint denied to management',manager.get('/api/college/pin').status_code==403)
form={'item':'Revision test','quantity':'3','category':'Equipment','reason':'For QA','estimated_unit_cost':'12.50'}
check('PIN required after enrollment',hod.post('/api/inventory',data=form).status_code==403)
r=hod.post('/api/inventory',data={**form,'pin':pin})
check('Valid PIN sends demand',r.status_code==200)
iid=r.json['id']
check('Precise cost stored in paise',hod.get('/api/records/inventory/'+iid).json['record']['estimated_unit_cost']==1250)
url='/reports/college?dataset=inventory&layout=blank&id='+iid
check('Demand print preview total',b'37.50' in hod.get(url).data)
check('Cross-department print access denied',other.get(url).status_code==404)
check('Scoped logs visible',hod.get('/api/college/logs/inventory/'+iid).status_code==200)
check('Logs cross-department denied',other.get('/api/college/logs/inventory/'+iid).status_code==404)
check('Department filter CSV',b'Revision test' in dean.get('/reports/download?dataset=inventory&format=csv&department=Anatomy&period=7').data)
check('Wrong department filter CSV',b'Revision test' not in dean.get('/reports/download?dataset=inventory&format=csv&department=Physiology&period=7').data)
doc=io.BytesIO();pdf=canvas.Canvas(doc);pdf.drawString(20,20,'test');pdf.save();doc.seek(0)
r=civil.post('/api/pio-reports',data={'category':'Safety','title':'Safety test','details':'PDF test','report_date':date.today().isoformat(),'attachment':(doc,'support.pdf')})
check('PIU supporting PDF accepted',r.status_code==200)
pid=r.json['id'];att=civil.get('/api/records/pio/'+pid).json['record']['attachment']
check('PIU authorized attachment',civil.get('/attachments/'+att).status_code==200)
check('PIU unrelated attachment denied',electrical.get('/attachments/'+att).status_code==403)
check('PIU report permission',civil.get('/reports/college?dataset=pio&id='+pid).status_code==200)
check('PIU cross-department denied',electrical.get('/reports/college?dataset=pio&id='+pid).status_code==404)
r=hod.post('/api/college/condemnations',json={'item':'Old chair','quantity':2,'description':'Broken','pin':pin,'department':'Physiology'})
check('Condemnation submitted',r.status_code==200)
rid=r.json['id']
check('Condemnation scope enforced',other.get('/api/college/condemnations').json['rows']==[])
check('HOD cannot approve condemnation',hod.patch('/api/college/condemnations/'+str(rid),json={'status':'Approved'}).status_code==403)
check('Dean approves condemnation',dean.patch('/api/college/condemnations/'+str(rid),json={'status':'Approved'}).status_code==200)
check('Condemnation report includes quantity and description',b'Old chair' in hod.get('/reports/college?dataset=condemnations').data)
check('Other department cannot print condemnation',other.get('/reports/college?dataset=condemnations&id='+str(rid)).status_code==404)
check('Management cannot access condemnations',manager.get('/api/college/condemnations').status_code==403)
for c in (dean,hod,other,civil,electrical,manager,accounts):
    check('Role dashboard renders',c.get('/dashboard').status_code==200)
print('TOTAL',checks)
