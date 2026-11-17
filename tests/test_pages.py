"""Integration checks for navigation, unfinished-feature boundaries, and cleanup."""
from html.parser import HTMLParser
from io import BytesIO
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import runpy

from werkzeug.datastructures import FileStorage

from app import app, index, MAX_FILE_BYTES


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in {"href", "src", "action"} and value and value.startswith("/"):
                self.urls.add(value)


class PageTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_production_configuration_uses_host_port_without_debug(self):
        with patch.dict("os.environ", {"PORT": "12345"}):
            config = runpy.run_path("gunicorn.conf.py")
        self.assertEqual(config["bind"], "0.0.0.0:12345")
        self.assertIsNone(config["accesslog"])
        self.assertFalse(app.debug)

    def test_routes_navigation_and_assets(self):
        urls = {"/", "/how-it-works", "/about", "/contact", "/faq", "/privacy"}
        for url in sorted(urls):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"Emerald RSJM", response.data)
                self.assertNotRegex(response.get_data(as_text=True), r'\b(?:Emerald|EMERALD)\b(?! RSJM)')
                self.assertIn(b'class="brand-wordmark" src="/static/emerald-rsjm-original-green.webp"', response.data)
                self.assertIn('aria-label="Emerald RSJM — Home"', response.get_data(as_text=True))
                self.assertIn(b'<title>Emerald RSJM', response.data)
                self.assertEqual(response.data.count(b'class="career-hero"'), 1)
                self.assertIn('A new chapter. A world of possibilities.', response.get_data(as_text=True))
                self.assertIn('Discover jobs that match your skills, experience and education—with EMERALD RSJM.', response.get_data(as_text=True))
                self.assertIn(b'class="button banner-cta" href="/#resume-upload">Explore my matches', response.data)
                self.assertIn(b'href="/#resume-upload"', response.data)
                self.assertIn(b'aria-current="page"', response.data)
                self.assertIn(b"/static/emerald-gem-original-green.webp", response.data)
                self.assertIn(b'aria-controls="public-navigation"', response.data)
                self.assertIn(b'aria-expanded="false"', response.data)
                self.assertIn(b'id="public-navigation"', response.data)
                self.assertNotIn(b"/admin/sign-in", response.data)
                self.assertNotIn(b"Microsoft sign-in", response.data)
                parser = References()
                parser.feed(response.get_data(as_text=True))
                for reference in parser.urls:
                    with self.client.get(reference) as linked_response:
                        self.assertEqual(linked_response.status_code, 200, reference)
        with self.client.get("/static/emerald-gem-original-green.webp") as response:
            self.assertIn("image/webp", response.content_type)
        with self.client.get("/static/style.css") as response:
            self.assertIn("text/css", response.content_type)
        self.assertNotIn(b"No account needed for job seekers", self.client.get("/").data)
        self.assertIn(b'Emerald RSJM helps', self.client.get('/about').data)
        home = self.client.get("/").get_data(as_text=True)
        self.assertIn("Job matching is currently unavailable", home)
        self.assertIn("five PDF pages", home)
        self.assertIn("15,000 DOCX text characters", home)
        self.assertIn("file-requirements", home)

    def test_unfinished_features_cannot_submit_or_open_admin(self):
        contact = self.client.get("/contact").get_data(as_text=True)
        self.assertNotIn("<fieldset disabled", contact)
        self.assertIn('id="contact-form" data-demo="true"', contact)
        self.assertIn('id="contact-submit" type="submit" disabled', contact)
        self.assertIn("No request or attachment will be sent.", contact)
        self.assertIn("JavaScript is required for the demo check.", contact)
        self.assertNotIn("<script>", contact)
        self.assertIn('src="/static/navigation.js" defer', contact)
        self.assertIn("Contact submission is currently unavailable", contact)
        self.assertEqual(self.client.post("/contact", data={"message": "test"}).status_code, 503)
        self.assertEqual(self.client.post("/admin/sign-in").status_code, 404)
        for url in ("/admin/sign-in", "/dashboard", "/admin", "/design-preview/index.html"):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertIn("(optional)", contact)
        self.assertIn('id="contact-category"', contact)
        self.assertIn('id="contact-reference"', contact)
        self.assertIn('type="file"', contact)
        self.assertIn('maxlength="2000"', contact)
        self.assertIn('aria-describedby="contact-message-limit contact-message-count"', contact)
        self.assertIn('0 of 2,000 characters used', contact)
        self.assertIn('accept=".pdf,.png,.jpg,.jpeg" multiple', contact)
        for category in ("General enquiry", "Resume upload issue", "Job matches or results", "Website or technical issue", "Privacy or data concern", "Feedback or suggestion", "Other"):
            self.assertIn(category, contact)
        self.assertEqual(self.client.post("/contact", data={"attachment": (BytesIO(b"synthetic"), "test.pdf")}).status_code, 503)
        privacy = self.client.get("/privacy").get_data(as_text=True)
        self.assertIn("expire after 24 hours", privacy)
        self.assertIn("within 30 days", privacy)
        self.assertNotIn("They cannot view resumes or individual profiles", privacy)

    def test_public_copy_excludes_internal_operations(self):
        for url in ("/", "/how-it-works", "/about", "/contact", "/faq",
                    "/privacy", "/processing", "/results", "/analytics"):
            with self.subTest(url=url):
                text = self.client.get(url).get_data(as_text=True).lower()
                for internal in ("canada central", "canada east", "east us",
                                 "document intelligence", "regional sql", "database admins",
                                 "quarantine", "hourly cleanup", "retried and escalated",
                                 "service-side cleanup", "operating-system temporary storage",
                                 "email trash", "administrator dashboard", "clean scan reduces risk",
                                 "clean check cannot guarantee"):
                    self.assertNotIn(internal, text)
        privacy = self.client.get("/privacy").get_data(as_text=True)
        for essential in ("use your resume", "Essential cookies", "authorised personnel",
                          "24 hours", "30 days", "Backup copies", "United States",
                          "IP addresses", 'href="/contact"'):
            self.assertIn(essential, privacy)
        for path in ("/docs/Azure_Runbook.md", "/docs/Approved_Policy_Decisions.md",
                     "/infra/regional.json", "/design-preview/preview.js"):
            self.assertEqual(self.client.get(path).status_code, 404)

    def test_upload_stream_closed_for_success_and_rejections(self):
        # Invoke the route with tracked uploads to check its finally block directly.
        cases = [(b"%PDF-1.4\n%%EOF", "resume.pdf"), (b"bad", "resume.pdf"),
                 (b"", "resume.pdf"), (b"bad", "resume.txt"), (b"bad", ""),
                 (b"x" * (MAX_FILE_BYTES + 1), "resume.pdf")]
        for content, filename in cases:
            with self.subTest(filename=filename, size=len(content)):
                stream = BytesIO(content)
                upload = FileStorage(stream=stream, filename=filename)
                with app.test_request_context("/", method="POST"):
                    with patch("app.request", SimpleNamespace(method="POST", files={"resume": upload})):
                        index()
                self.assertTrue(stream.closed)
        stream = BytesIO(b"%PDF-1.4\n%%EOF")
        upload = FileStorage(stream=stream, filename="resume.pdf")
        with app.test_request_context("/", method="POST"):
            with patch("app.request", SimpleNamespace(method="POST", files={"resume": upload})):
                with patch("app.validate_format", side_effect=RuntimeError("validation failure")):
                    response, status = index()
                    self.assertEqual(status, 503)
                    self.assertIn("could not be completed", response)
                    self.assertNotIn("validation failure", response)
        self.assertTrue(stream.closed)


if __name__ == "__main__":
    unittest.main()
