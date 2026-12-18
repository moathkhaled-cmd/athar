"""Run python test_admin.py against a disposable classroom database."""
import tempfile,os
from pathlib import Path
folder=tempfile.TemporaryDirectory()
os.environ['ATHAR_DB']=str(Path(folder.name)/'app.sqlite')
import app
from accounts import pakistan_phone
assert pakistan_phone('0300-1234567') == pakistan_phone('+92 300 1234567')
try:
    pakistan_phone('+971 50 123 4567')
except ValueError:
    pass
else:
    raise AssertionError('Expected a Pakistani mobile number')
app.app.testing=True
def client():
    c=app.app.test_client()
    assert c.get('/').status_code==200
    return c
def send(c,url,**data):
    with c.session_transaction() as session:data['token']=session['token']
    r=c.post(url,data=data,follow_redirects=True)
    assert r.status_code==200,(url,r.status_code)
    assert b'notice error' not in r.data,(url,r.data[:1700])
    return r.data
def login(user):
    c=client()
    send(c,'/signin',email=user+'@example.test',password='SchoolKit25')
    return c
contact=dict(phone='0300 1234567',location='City Square',coordinates='25.2,55.3')
c=client()
auth=dict(email='test@example.test',password='password123')
send(c,'/register',**auth,name='Test',confirm='password123',**contact)

admin=client()
_,email,pw=app.DB.with_suffix('.admin.txt').read_text().splitlines()
send(admin,'/signin',email=email,password=pw)
assert c.get('/admin').status_code==403
with c.session_transaction() as s:
    token=s['token']
assert c.post('/admin',data=dict(token=token,action='charity',name='Restricted')).status_code==403
with admin.session_transaction() as s:
    token=s['token']
assert admin.post('/admin',data=dict(token=token,id=6,action='block'),follow_redirects=True).data.find(b'Use another administrator')>=0
for tab in ['overview','users','organizations','orders','requests']:
    assert admin.get('/admin?tab='+tab).status_code==200
send(admin,'/admin',action='charity',name='Karachi Help')
send(admin,'/manage?org=4',action='kit',name='Basic pack',item_1=1)
assert b'Basic pack' in c.get('/help').data
data=dict(id=7,action='edit',role='member',name='User Name',email=auth['email'],phone='+92 300 1234567',city='Karachi')
send(admin,'/admin',**data)
assert c.get('/activity').status_code==303
c.get('/signin')
send(c,'/signin',**auth)
assert c.get('/help').status_code in (302,303,403)
with c.session_transaction() as s:
    token=s['token']
for post,action in [(6,'offer'),(7,'book')]:
    assert c.post('/respond/'+str(post),data=dict(token=token,action=action,quantity=1,**contact)).status_code==403
data['role']='4'
send(admin,'/admin',**data)
send(admin,'/admin',action='password',id=7,password='Password12',confirm='Password12')
staff=client()
send(staff,'/signin',email=auth['email'],password='Password12')
assert b'Karachi Help' in staff.get('/manage?org=1').data
send(admin,'/admin',action='block',id=7)
assert staff.get('/manage').status_code==303
blocked=client()
with blocked.session_transaction() as s:
    token=s['token']
blocked.post('/signin',data=dict(token=token,email=auth['email'],password='Password12'))
with blocked.session_transaction() as s:
    assert not s.get('user')
send(admin,'/admin',action='unblock',id=7)
send(admin,'/admin',action='remove',id=7,confirmation=auth['email'])
assert b'test@example.test' not in admin.get('/admin?tab=users').data
for action in ['approve','dispatch','fulfill']:
    send(admin,'/manage?org=1',action=action,id=1)
print('admin passed')
