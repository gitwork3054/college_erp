"""Only original demo roles are offered; the retired visitor identity is rejected."""
import os, secrets, sys, tempfile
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
            self.roles = []
            self.feed(response.get_data(as_text=True))
        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == 'input' and 'name' in attrs:
                self.values[attrs['name']] = attrs.get('value', '')
            if tag == 'button' and 'data-u' in attrs:
                self.roles.append(attrs['data-u'])

    client = erp.app.test_client()
    response = client.get('/')
    fields = Fields(response)
    assert set(fields.roles) == set(erp.USERS) and len(fields.roles) == 15
    assert 'Public demo (read-only)' not in response.get_data(as_text=True)
    assert fields.values['username'] == 'dean'
    assert fields.values['password'] == erp.PUBLIC_DEMO_PASSCODE
    assert erp.get_account(erp.PUBLIC_DEMO_USERNAME) is None
    assert client.post('/',data=dict(fields.values,username=erp.PUBLIC_DEMO_USERNAME)).status_code == 200
    assert client.get('/dashboard').status_code == 302
    # Existing signed sessions for the retired visitor are invalidated.
    with client.session_transaction() as session:
        session.update(username=erp.PUBLIC_DEMO_USERNAME, role='Visitor', auth_version=2)
    assert client.get('/api/advanced/bootstrap').status_code == 401
    assert client.post('/',data={**Fields(client.get('/')).values,'username':'dean'}).status_code == 302
    assert client.get('/api/advanced/bootstrap').json['role'] == 'Dean'
    print('PASS: exactly fifteen original demo options, Dean default, retired visitor denied')
