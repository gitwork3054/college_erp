"""Public demo role selection never exposes staff passwords or bypasses protected accounts."""
import os, sys, tempfile, secrets
from html.parser import HTMLParser
sys.path.insert(0,os.getcwd())

with tempfile.TemporaryDirectory() as d:
    os.environ.update(DATABASE_PATH=d+'/test.sqlite',UPLOAD_DIR=d+'/uploads',
                      SECRET_KEY=secrets.token_hex(32),ERP_DEMO_MODE='1',ERP_DEMO_PASSWORD=secrets.token_urlsafe(24))
    import app as erp
    from werkzeug.security import generate_password_hash

    class Login(HTMLParser):
        def __init__(self,resp):
            super().__init__()
            self.fields={}
            self.roles={}
            self.feed(resp.get_data(as_text=True))
        def handle_starttag(self,tag,attrs):
            a=dict(attrs)
            if tag=='input' and 'name' in a:self.fields[a['name']]=a.get('value','')
            if tag=='button' and 'data-u' in a:self.roles[a['data-u']]=a.get('data-p','')
        def select(self,username):
            return dict(self.fields,username=username,password=self.roles[username])

    clients={}
    for name,account in erp.USERS.items():
        c=erp.app.test_client()
        page=Login(c.get('/'))
        assert set(page.roles)==set(erp.USERS) and set(page.roles.values())=={erp.PUBLIC_DEMO_PASSCODE}
        assert erp.DEMO_PASSWORD not in page.roles.values()
        assert c.post('/', data=page.select(name)).status_code==302, name
        assert c.get('/dashboard').status_code==200,name
        identity=c.get('/api/advanced/bootstrap').json
        assert identity['role']==account['role'] and identity['department']==account['department']
        assert identity['demo_role_login'] is True
        clients[name]=c
        print('PASS',name,'role autofill and dashboard')

    a=erp.app.test_client(); b=erp.app.test_client()
    first=Login(a.get('/')); second=Login(b.get('/'))
    assert first.roles['dean'] == second.roles['dean'] == erp.PUBLIC_DEMO_PASSCODE
    assert first.fields['demo_login_ticket'] != second.fields['demo_login_ticket']
    assert b.post('/',data=dict(second.select('dean'),demo_login_ticket=first.fields['demo_login_ticket'])).status_code==200
    assert b.post('/',data=dict(second.select('dean'),password=secrets.token_urlsafe(16))).status_code==200
    assert b.get('/dashboard').status_code==302
    dean=clients['dean']
    with dean.session_transaction() as session: csrf=session['csrf']
    for method,path in [('POST','/api/advanced/accounts'),('PATCH','/api/advanced/accounts/hod_anatomy'),
                        ('POST','/api/advanced/2fa/setup'),('POST','/api/advanced/2fa/confirm'),
                        ('POST','/api/notification-settings'),('GET','/api/notification-settings')]:
        assert dean.open(path,method=method,headers={'X-CSRF-Token':csrf},json={}).status_code==403,path
    hod=clients['hod_anatomy']
    with hod.session_transaction() as session: csrf=session['csrf']
    assert hod.post('/api/college/pin',headers={'X-CSRF-Token':csrf},json={}).status_code==403
    assert hod.get('/api/advanced/accounts').status_code==403
    assert hod.get('/api/records/complaints/CMP-1002').status_code==404
    assert dean.get('/api/records/complaints/CMP-1002').status_code==200

    # A staff password set after issuance invalidates both old tickets and logged-in public sessions.
    staff_password=secrets.token_urlsafe(24)
    with erp.db() as conn:
        conn.execute('INSERT INTO user_passwords VALUES (?,?)',('hod_anatomy',generate_password_hash(staff_password)))
    assert hod.get('/dashboard').status_code==302
    assert a.post('/', data=first.select('hod_anatomy')).status_code==200
    protected=Login(a.get('/'))
    assert protected.roles['hod_anatomy']==''
    assert a.post('/',data=dict(protected.fields,username='hod_anatomy',password=staff_password)).status_code==302
    assert a.get('/api/advanced/bootstrap').json['demo_role_login'] is False
    # Even an issued demo ticket cannot be used in production.
    erp.DEMO_MODE=False
    assert not Login(b.get('/')).roles
    assert dean.get('/dashboard').status_code==302
    print('PASS: session-bound demo tickets, protected staff authentication, access controls, production disabled')
