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
        self.assertIn(b'Your request was saved for support',r.data);self.assertNotIn(b'Front-end demo',r.data);self.assertNotIn(b'email was sent',r.data)
        self.backend.contact.assert_called_once()
    def test_demo_default_never_calls_intake_even_direct_post(self):
        with patch.dict(os.environ,{'EMERALD_CONTACT_MODE':'demo'}):
            self.assertIn(b'Contact requests are temporarily unavailable',self.client.get('/contact').data)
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
        self.assertEqual(r.data.count(b'Contact requests are temporarily unavailable'),1);self.assertRegex(r.data,rb'<button id="contact-submit"[^>]*disabled')
    def test_text_only_rejects_every_file_part_before_intake(self):
        self.assertRegex(self.page.data,rb'<input[^>]*id="contact-attachment"[^>]*disabled')
        self.assertNotIn(b'multipart/form-data',self.page.data)
        self.assertIn(b'Attachments are currently unavailable.',self.page.data)
        variants=[{'attachments':(BytesIO(b'x'),'a.png')},
                  {'attachments':(BytesIO(b''),'')},
                  {'unknown':(BytesIO(b'x'),'a.png')},
                  {'attachments':[(BytesIO(b'x'),'a.pdf'),(BytesIO(b'x'),'b.jpg')]},
                  {'attachments':(BytesIO(b'x'*(6*1024*1024)),'a.png')}]
        for data in variants:
            with self.subTest(kind=next(iter(data))):
                response=self.post(**data)
                self.assertIn(response.status_code,(400,413))
                self.assertNotIn(b'Your request has been received',response.data)
        self.backend.contact.assert_not_called()
    def test_header_link_order_and_supplied_assets(self):
        home=self.client.get('/').data
        nav=home.split(b'id="public-navigation"')[1].split(b'</nav>')[0]
        self.assertLess(nav.index(b'>Home</a>'),nav.index(b'>How it works</a>'))
        self.assertRegex(nav,rb'href="/"\s+aria-current="page"[^>]*>Home</a>')
        brand=home.split(b'header-branding-row')[1].split(b'</a>')[0]
        self.assertEqual(brand.count(b'<img'),1)
        self.assertIn(b'class="brand-logo" src="/static/logo-c-brand-green.png"',brand)
        self.assertIn(b'width="3340" height="538"',brand)
        self.assertNotIn(b'brand-gem',brand)
        self.assertIn(b'alt="Emerald RSJM"',brand)
        self.assertLess(home.index(b'</nav>'),home.index(b'header-branding-row'))
        with self.client.get('/static/logo-c-brand-green.png') as response:
            self.assertEqual(response.status_code,200)
            self.assertIn('image/png',response.content_type)
            import hashlib
            self.assertEqual(hashlib.sha256(response.data).hexdigest(),'063fb9f874b23cefcc25a381617f64c65f1d3349aa776b7c86e0e16832c0357c')
    def test_faq_and_privacy_do_not_offer_current_attachment_intake(self):
        for route in ('/faq','/privacy'):
            page=self.client.get(route).data
            self.assertIn(b'Contact currently accepts text only; attachments are not accepted.',page)
        self.assertIn(b'Previously submitted attachments remain in private storage',self.client.get('/privacy').data)

    def test_closed_modes_never_offer_demo_or_enabled_submission(self):
        for mode in ('demo','closed','unknown',''):
            with patch.dict(os.environ,{'EMERALD_CONTACT_MODE':mode}):
                page=self.client.get('/contact').data
                self.assertIn(b'Contact requests are temporarily unavailable',page)
                self.assertRegex(page,rb'<button id="contact-submit"[^>]*disabled[^>]*>Send request</button>')
                self.assertNotIn(b'Check request (demo)',page);self.assertNotIn(b'Front-end demo',page)
                self.assertIn(b'href="/privacy"',page)
        self.backend.contact.assert_not_called()

    def test_live_caption_spacing_and_disabled_attachment(self):
        self.assertIn(b'>Send request</button>',self.page.data)
        self.assertNotIn(b'Front-end demo',self.page.data)
        self.assertIn(b'class="contact-message-heading"',self.page.data)
        self.assertIn(b'id="contact-message-limit"',self.page.data)
        self.assertIn(b'aria-disabled="true"',self.page.data)

    def test_unknown_mode_cannot_activate_live(self):
        with patch.dict(os.environ,{'EMERALD_CONTACT_MODE':'unexpected'}):
            self.assertIn(b'data-available="true"',self.page.data)
            r=self.post();self.assertEqual(r.status_code,503)
        self.backend.contact.assert_not_called()
