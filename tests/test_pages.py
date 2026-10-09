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
        urls = {"/", "/how-it-works", "/about", "/contact", "/faq", "/privacy", "/admin/sign-in"}
        for url in sorted(urls):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"Emerald", response.data)
                self.assertIn(b'aria-current="page"', response.data)
                self.assertIn(b"/static/emerald.svg", response.data)
                parser = References()
                parser.feed(response.get_data(as_text=True))
                for reference in parser.urls:
                    with self.client.get(reference) as linked_response:
                        self.assertEqual(linked_response.status_code, 200, reference)
        with self.client.get("/static/emerald.svg") as response:
            self.assertIn("image/svg+xml", response.content_type)
        with self.client.get("/static/style.css") as response:
            self.assertIn("text/css", response.content_type)
        self.assertNotIn(b"No account needed for job seekers", self.client.get("/").data)
        home = self.client.get("/").get_data(as_text=True)
        self.assertIn("Validation-only demo", home)
        self.assertIn("not a personal resume", home)
        self.assertIn("demo-guidance", home)

    def test_unfinished_features_cannot_submit_or_open_admin(self):
        contact = self.client.get("/contact").get_data(as_text=True)
        self.assertIn("<fieldset disabled", contact)
        self.assertNotIn("<form", contact)
        self.assertNotIn("<script", contact)
        self.assertIn("Sending unavailable", contact)
        self.assertEqual(self.client.post("/contact", data={"message": "test"}).status_code, 405)
        signin = self.client.get("/admin/sign-in").get_data(as_text=True)
        self.assertIn("Microsoft authentication is not connected", signin)
        self.assertNotIn("/dashboard", signin)
        self.assertEqual(self.client.post("/admin/sign-in").status_code, 405)
        for url in ("/dashboard", "/admin", "/results", "/processing"):
            self.assertEqual(self.client.get(url).status_code, 404)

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
                    with self.assertRaises(RuntimeError):
                        index()
        self.assertTrue(stream.closed)


if __name__ == "__main__":
    unittest.main()
