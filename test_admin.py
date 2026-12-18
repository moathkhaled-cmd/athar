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
# Dashboard controls must remain on the selected record after approval.
def rejected(actor, path, **fields):
    with actor.session_transaction() as state:
        fields['token'] = state['token']
    response = actor.post(path, data=fields, follow_redirects=True)
    assert b'notice error' in response.data
    return response.data

noor = login('noor')
send(noor, '/help', kit=1, quantity=44, **contact)
send(noor, '/help', kit=3, quantity=26, **contact)
send(noor, '/help', kit=4, quantity=1, **contact)
overview = send(admin, '/manage?org=1', action='approve', id=2, back='overview')
assert b'REQ-0002' in overview and b'data-focus="2"' in overview and b'Kits reserved' in overview
assert b'Approved' in noor.get('/activity?view=requests').data
assert b'already changed' in rejected(admin, '/manage?org=1', action='approve', id=2, back='requests')
assert b'Only 25 kits' in rejected(admin, '/manage?org=1', action='approve', id=3)
assert b'Only 0 kits' in rejected(admin, '/manage?org=3', action='approve', id=4)
assert b'open requests' in rejected(admin, '/admin', action='remove', id=2, confirmation='noor@example.test')
assert b'open requests' in rejected(admin, '/admin', action='edit', id=2, name='Noor', email='noor@example.test', role='1')
send(admin,'/manage?org=1',action='dispatch',id=2,back='requests')
assert b'Out for delivery' in noor.get('/activity').data
send(admin,'/manage?org=1',action='fulfill',id=2,back='requests')
rejected(admin,'/manage?org=1',action='fulfill',id=2)
send(admin,'/manage?org=1',action='decline',id=3,back='requests')
assert b'Declined' in noor.get('/activity').data
print('Dashboard, shared stock and conflicting actions passed')

def live(actor, since=0):
    with actor.session_transaction() as state:
        token = state['token']
    response = actor.get('/live?page=/activity&since=' + str(since), headers={'X-Athar':token})
    assert response.status_code == 200
    return response.get_json()

sami = login('sami')
west = login('westside')
west_before = live(west)
before = live(admin)
assert live(sami)['unread'] == 0
assert sami.get('/live').status_code == 401
send(sami, '/help', kit=3, quantity=1, **contact)
pending = live(sami)
assert live(admin)['unread'] == before['unread'] + 1
assert live(west) == west_before
assert 'Pending review' in pending['activity']
send(admin, '/manage?org=1', action='approve', id=5, back='requests')
approved = live(sami, pending['latest'])
assert 'Request approved' in approved['message'] and 'Pending review' not in approved['activity']
assert 'activity' not in live(sami, approved['latest'])
rejected(admin, '/manage?org=1', action='approve', id=5)
assert live(sami)['latest'] == approved['latest']
send(sami, '/notifications', through=pending['latest'])
assert live(sami)['unread'] == 1
send(sami, '/notifications', through=approved['latest'])
assert live(sami)['unread'] == 0
assert live(admin)['unread'] == before['unread'] + 2
assert b'REQ-0005' not in noor.get('/notifications').data
print('Live updates, event isolation and unread counts passed')

# Verify live dashboard changes without navigating back to /admin.
def dashboard(actor, tab, version=''):
    with actor.session_transaction() as state:
        token = state['token']
    response = actor.get('/live', query_string=dict(page='/admin', tab=tab, version=version),
                         headers={'X-Athar':token})
    assert response.status_code == 200
    return response.get_json()

start = dashboard(admin, 'overview')
assert 'dashboard' not in dashboard(admin, 'overview', start['version'])
assert 'dashboard' not in dashboard(sami, 'overview')
assert 'dashboard' not in dashboard(west, 'requests')
send(sami, '/help', kit=2, quantity=1, **contact)
updated = dashboard(admin, 'overview', start['version'])
assert 'REQ-0006' in updated['dashboard']
assert 'aria-label="pending" max="6" value="2"' in updated['dashboard']
assert 'REQ-0006' in dashboard(admin, 'requests')['dashboard']
send(sami, '/respond/6', action='offer', quantity=1, **contact)
donated = dashboard(admin, 'overview', updated['version'])
assert '5 of 6 received' in donated['dashboard'] and '--share:83%' in donated['dashboard']
assert 'DON-0006' in dashboard(admin, 'orders')['dashboard']
print('Live dashboard figures, charts, lists and access checks passed')

# A hospital is a separate organization. Staff can only manage their own drives.
assert b'Add hospital' in admin.get('/admin?tab=organizations').data
hospital_name = 'مستشفى الأمل'
created = send(admin, '/admin', action='hospital', name=hospital_name)
assert hospital_name.encode() in created and b'New blood drive' in created
assert b'Create a kit' not in created
rejected(admin, '/admin', action='hospital', name=hospital_name)
send(admin, '/manage?org=5', action='drive', title='Hope drive', venue='Main hall',
     date='2030-12-31T09:00', limit=12)
assert b'Hope drive' in sami.get('/give').data
assert b'Hope drive' not in login('hospital').get('/manage?org=5').data
assert b'Add hospital' not in sami.get('/').data
from guide import answer, GUIDE
assert answer('تتبع طلبي') == GUIDE[0][1]
assert answer('حجز موعد للتبرع بالدم') == GUIDE[3][1]
print('Hospital creation, staff separation and Arabic questions passed')
