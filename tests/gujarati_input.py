"""Gujarati entry persists server-side across roles and both language settings."""
import os, sys, tempfile, secrets
sys.path.insert(0,os.getcwd())
from gujarati import convert
assert convert('pani ni taklif') == 'પાણીની તકલીફ'
assert convert('pankho chalu nathi') == 'પંખો ચાલુ નથી'
assert convert('Water leakage','english') == 'પાણીનું લીકેજ'
assert convert('Need 5 new chairs','english') == '5 નવી ખુરશીઓ જોઈએ છે'
assert convert('Fan is not working','english') == 'પંખો કામ કરતું નથી'
assert convert('CMP-1001 water leakage','english') == 'CMP-1001 પાણીનું લીકેજ'
assert convert('પાણીની તકલીફ','english') == 'પાણીની તકલીફ'
assert convert('પાણીની તકલીફ','phonetic') == 'પાણીની તકલીફ'
assert convert('https://college.example/abc','english') == 'https://college.example/abc'
with tempfile.TemporaryDirectory() as d:
    os.environ.update(DATABASE_PATH=d+'/test.sqlite',UPLOAD_DIR=d+'/uploads',
                      SECRET_KEY=secrets.token_hex(32),ERP_DEMO_MODE='1',ERP_DEMO_PASSWORD=secrets.token_urlsafe(24))
    import app as erp
    from flask.testing import FlaskClient
    class Client(FlaskClient):
        def open(self,*args,**kwargs):
            if kwargs.get('method','GET').upper() in {'POST','PATCH','DELETE','PUT'}:
                with self.session_transaction() as s:
                    s.setdefault('csrf',secrets.token_urlsafe(24)); token=s['csrf']
                kwargs['headers']={**dict(kwargs.get('headers') or {}),'X-CSRF-Token':token}
            return super().open(*args,**kwargs)
    erp.app.test_client_class=Client
    def client(name):
        c=erp.app.test_client()
        assert c.post('/',data={'username':name,'password':erp.DEMO_PASSWORD}).status_code==302
        return c
    hod=client('hod_anatomy'); dean=client('dean'); manager=client('manager_equipment'); pio=client('pio_electrical')
    gu={'X-ERP-Language':'gu','X-ERP-Gujarati-Input':'phonetic'}
    en_to_gu={'X-ERP-Language':'gu','X-ERP-Gujarati-Input':'english'}
    r=hod.post('/api/complaints',data={'category':'Equipment','priority':'High','subject':'pani ni taklif','description':'pankho chalu nathi'},headers=gu)
    assert r.status_code==200,r.get_data(as_text=True)
    cid=r.json['id']
    for viewer in [hod,dean,manager]:
        record=viewer.get('/api/records/complaints/'+cid).json['record']
        assert record['subject']=='પાણીની તકલીફ' and record['description']=='પંખો ચાલુ નથી',record
        assert record['category']=='Equipment' and record['priority']=='High'
        assert 'પાણીની તકલીફ' in viewer.get('/dashboard').get_data(as_text=True)
    assert client('hod_physiology').get('/api/records/complaints/'+cid).status_code==404
    r=hod.post('/api/inventory',data={'category':'Equipment','priority':'Medium','item':'new chairs','reason':'Need 5 new chairs','quantity':'5'},headers=en_to_gu)
    assert r.status_code==200,r.get_data(as_text=True)
    inv=dean.get('/api/records/inventory/'+r.json['id']).json['record']
    assert inv['item']=='નવી ખુરશીઓ' and inv['reason']=='5 નવી ખુરશીઓ જોઈએ છે' and inv['quantity']==5,inv
    assert dean.patch('/api/complaints/'+cid,json={'remarks':'Please repair the projector.'},headers=en_to_gu).status_code==200
    assert hod.get('/api/records/complaints/'+cid).json['record']['remarks']=='કૃપા કરીને પ્રોજેક્ટરની મરામત કરો.'
    r=pio.post('/api/pio-reports',data={'category':'Fan','report_type':'Demand','title':'Fan is not working','details':'Please repair the fan.'},headers=en_to_gu)
    assert r.status_code==200,r.get_data(as_text=True)
    assert dean.get('/api/records/pio/'+r.json['id']).json['record']['title']=='પંખો કામ કરતું નથી'
    r=dean.post('/api/advanced/ops/assets',json={'title':'new table','department':'Anatomy','category':'Equipment','serial':'ABC-123','location':'classroom'},headers=en_to_gu)
    assert r.status_code==200,r.get_data(as_text=True)
    rows=hod.get('/api/advanced/ops/assets').json['rows']
    asset=next(x for x in rows if x['id']==r.json['id'])
    assert asset['title']=='નવું ટેબલ' and asset['serial']=='ABC-123' and asset['location']=='વર્ગખંડ',asset
    preview=hod.post('/api/gujarati/convert',json={'text':'Water leakage','mode':'english'})
    assert preview.json['text']=='પાણીનું લીકેજ'
    r=hod.post('/api/complaints',data={'category':'Equipment','priority':'High','subject':'English record','description':'Unchanged English'})
    assert r.status_code==200 and dean.get('/api/records/complaints/'+r.json['id']).json['record']['subject']=='English record'
    old=r.json['id']
    assert dean.patch('/api/complaints/'+old,json={'subject':'English record','description':'Unchanged English','remarks':'Water leakage'},headers=en_to_gu).status_code==200
    edited=hod.get('/api/records/complaints/'+old).json['record']
    assert edited['subject']=='English record' and edited['description']=='Unchanged English' and edited['remarks']=='પાણીનું લીકેજ'
    print('PASS: phonetic typing, English domain translation, persisted Gujarati across roles, protected scope, advanced records, English unchanged')
