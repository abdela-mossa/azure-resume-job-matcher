"""M5.5 Web states and requested header; synthetic controlled backend only."""
from pathlib import Path
from unittest.mock import Mock,patch
from io import BytesIO
import os,re,unittest
from app import app
from emerald.errors import Invalid,Unavailable

class ContactWebGate(unittest.TestCase):
    def setUp(self):
        self.backend=Mock();self.backend.session.return_value=('synthetic',{'csrf':'synthetic-csrf'})
        self.env=patch.dict(os.environ,{'EMERALD_SECRET':'M55_LOCAL_ONLY_'*4,'EMERALD_BACKEND_ENABLED':'true','EMERALD_SUPPORT_ENABLED':'true','EMERALD_CONTACT_MODE':'live'})
        self.env.start();self.addCleanup(self.env.stop)
        p=patch('app.get_backend',return_value=self.backend);p.start();self.addCleanup(p.stop)
        self.client=app.test_client();self.page=self.client.get('/contact',base_url='https://localhost')
        self.data={k:re.search(('name="'+k+'" value="([^"]+)"').encode(),self.page.data).group(1).decode() for k in ['csrf_token','idempotency_key']}
        self.data.update(email='synthetic@example.invalid',category='technical',subject='Synthetic <subject>',message='Synthetic <script>private</script>')
    def post(self,**changes):return self.client.post('/contact',base_url='https://localhost',data={**self.data,**changes})
    def test_live_accepted_is_saved_not_delivery_and_not_email(self):
        self.backend.contact.return_value='00000000-0000-0000-0000-000000000001'
        r=self.post();self.assertEqual(r.status_code,200)
        self.assertIn(b'Your request was saved for support',r.data);self.assertIn(b'does not confirm Boards delivery or an email reply',r.data)
        self.backend.contact.assert_called_once()
    def test_demo_default_never_calls_intake_even_direct_post(self):
        with patch.dict(os.environ,{'EMERALD_CONTACT_MODE':'demo'}):
            self.assertIn(b'data-demo="true"',self.client.get('/contact').data)
            self.assertEqual(self.post().status_code,503)
        self.backend.contact.assert_not_called()
    def test_unavailable_editable_but_no_false_acceptance(self):
        self.backend.require_component.side_effect=Unavailable('private SDK text')
        page=self.client.get('/contact');self.assertIn(b'data-available="false"',page.data)
        self.assertNotIn(b'<fieldset disabled',page.data)
        r=self.post();self.assertEqual(r.status_code,503);self.assertNotIn(b'Your request has been received',r.data)
        self.assertNotIn(b'private SDK text',r.data);self.backend.contact.assert_not_called()
    def test_invalid_preserves_escaped_fields_and_same_key(self):
        self.backend.contact.side_effect=Invalid('private internals')
        r=self.post();self.assertEqual(r.status_code,400)
        self.assertIn(b'Synthetic &lt;subject&gt;',r.data);self.assertIn(b'&lt;script&gt;private&lt;/script&gt;',r.data)
        self.assertIn(self.data['idempotency_key'].encode(),r.data);self.assertNotIn(b'private internals',r.data)
    def test_uncertain_never_receives_false_receipt(self):
        self.backend.contact.side_effect=TimeoutError('private SDK text')
        r=self.post();self.assertEqual(r.status_code,503);self.assertNotIn(b'Your request has been received',r.data)
        self.assertIn(b'reselect any attachment',r.data)
    def test_one_optional_attachment_contract(self):
        self.assertNotIn(b' multiple',self.page.data);self.assertIn(b'One optional PDF, PNG or JPEG file, maximum 5 MB',self.page.data)
        self.backend.contact.return_value='00000000-0000-0000-0000-000000000001'
        r=self.post(attachments=(BytesIO(b'%PDF-1.4\n%%EOF'),'synthetic.pdf'))
        self.assertEqual(r.status_code,200);self.assertEqual(len(self.backend.contact.call_args.args[-1]),1)
        self.backend.contact.reset_mock()
        r=self.post(attachments=[(BytesIO(b'x'),'a.pdf'),(BytesIO(b'x'),'b.pdf')]);self.assertEqual(r.status_code,400)
        self.backend.contact.assert_not_called()
    def test_header_link_order_and_supplied_assets(self):
        home=self.client.get('/').data
        nav=home.split(b'id="public-navigation"')[1].split(b'</nav>')[0]
        self.assertLess(nav.index(b'>Home</a>'),nav.index(b'>How it works</a>'))
        self.assertRegex(nav,rb'href="/"\s+aria-current="page"[^>]*>Home</a>')
        brand=home.split(b'header-branding-row')[1].split(b'</a>')[0]
        self.assertEqual(brand.count(b'<img'),1)
        self.assertIn(b'class="brand-logo" src="/static/emerald-gem-rsjm-v3.png"',brand)
        self.assertIn(b'width="4400" height="376"',brand)
        self.assertNotIn(b'brand-gem',brand)
        self.assertLess(home.index(b'</nav>'),home.index(b'header-branding-row'))
        with self.client.get('/static/emerald-gem-rsjm-v3.png') as response:
            self.assertEqual(response.status_code,200)
            self.assertIn('image/png',response.content_type)
            import hashlib
            self.assertEqual(hashlib.sha256(response.data).hexdigest(),'abd7d99062078f9aeb9ed329c64b48eeaac6d5f702f8a29ddcebfa1f64e910ff')
    def test_unknown_mode_cannot_activate_live(self):
        with patch.dict(os.environ,{'EMERALD_CONTACT_MODE':'unexpected'}):
            self.assertIn(b'data-available="true"',self.page.data)
            r=self.post();self.assertEqual(r.status_code,503)
        self.backend.contact.assert_not_called()
