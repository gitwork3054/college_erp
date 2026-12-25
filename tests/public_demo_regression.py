"""The public demo is session-specific, read-only, and disabled in production."""
import os
import secrets
import sys
import tempfile
from html.parser import HTMLParser

sys.path.insert(0, os.getcwd())
with tempfile.TemporaryDirectory() as directory:
    os.environ.update(DATABASE_PATH=directory+'/test.sqlite', UPLOAD_DIR=directory+'/uploads',
                      SECRET_KEY=secrets.token_hex(32), ERP_DEMO_MODE='1', ERP_DEMO_PASSWORD=secrets.token_urlsafe(24))
    import app as erp

    class Fields(HTMLParser):
        def __init__(self, response):
            super().__init__()
            self.values = {}
            self.feed(response.get_data(as_text=True))
        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == 'input' and 'name' in attrs:
                self.values[attrs['name']] = attrs.get('value', '')

    visitor = erp.app.test_client()
    fields = Fields(visitor.get('/')).values
    assert fields['username'] == erp.PUBLIC_DEMO_USERNAME
    assert fields['password'] == erp.PUBLIC_DEMO_PASSCODE and fields['password'] != erp.DEMO_PASSWORD
    other = erp.app.test_client()
    other_fields = Fields(other.get('/')).values
    assert other_fields['password'] == fields['password']
    assert other_fields['demo_login_ticket'] != fields['demo_login_ticket']
    assert other.post('/', data={**other_fields, 'demo_login_ticket':fields['demo_login_ticket']}).status_code == 200
    assert other.get('/dashboard').status_code == 302
    assert visitor.post('/', data=fields).status_code == 302
    assert visitor.get('/dashboard').status_code == 200
    assert visitor.get('/api/advanced/bootstrap').json['role'] == 'Visitor'
    assert visitor.get('/api/records/complaints/CMP-1001').json['record']['can_edit'] is False
    assert visitor.get('/api/records/complaints/CMP-1002').status_code == 404
    assert visitor.get('/api/advanced/accounts').status_code == 403
    assert visitor.get('/api/advanced/2fa').status_code == 403
    assert visitor.get('/api/advanced/insights').status_code == 200
    assert visitor.get('/api/advanced/search?q=Anatomy').status_code == 200
    assert visitor.get('/reports/college?dataset=complaints&id=CMP-1001').status_code == 200
    with visitor.session_transaction() as session:
        assert 'demo_login_ticket' not in session
        csrf = session['csrf']
    for method, path in [('POST','/api/complaints'), ('PATCH','/api/complaints/CMP-1001'),
                         ('DELETE','/api/inventory/INV-501'), ('POST','/api/notification-settings')]:
        assert visitor.open(path, method=method, headers={'X-CSRF-Token':csrf}, json={}).status_code == 403
    dean = erp.app.test_client()
    dean_fields = Fields(dean.get('/')).values
    assert dean.post('/',data={**dean_fields,'username':'dean','password':erp.DEMO_PASSWORD}).status_code == 302
    assert dean.get('/api/advanced/bootstrap').json['role'] == 'Dean'
    erp.DEMO_MODE = False
    production = erp.app.test_client()
    production_fields = Fields(production.get('/')).values
    assert not production_fields['username'] and not production_fields['password']
    assert erp.get_account(erp.PUBLIC_DEMO_USERNAME) is None
    assert production.post('/',data={**production_fields,'username':erp.PUBLIC_DEMO_USERNAME,'password':fields['password']}).status_code == 200
    assert visitor.get('/dashboard').status_code == 302
    print('PASS: public demo prefill, session isolation, read-only scope, staff login, production disabled')
