"""Production presentation contracts; sample records exist only inside tests."""
from io import BytesIO
import unittest
from flask import render_template
from app import app


class ProductionUITests(unittest.TestCase):
    def render(self, partial, **data):
        with app.test_request_context("/"):
            return render_template("presentation/_" + partial + ".html", **data)

    def test_public_routes_have_no_fixture_or_progress_copy(self):
        c = app.test_client()
        for path in ("/", "/processing", "/results", "/analytics", "/contact", "/about", "/faq", "/how-it-works", "/privacy"):
            r = c.get(path)
            self.assertEqual(r.status_code, 200)
            h = r.get_data(as_text=True)
            self.assertEqual(h.count('class="career-hero"'), 1)
            self.assertEqual(h.count("<h1"), 1)
            for forbidden in ("synthetic", "demo", "preview", "not implemented", "temporary hosting", "being developed"):
                if path == "/contact" and forbidden == "demo":
                    self.assertIn("Front-end demo: submission is not connected.", h)
                else:
                    self.assertNotIn(forbidden, h.lower())
            self.assertIn("AI-edited composite · campus photo supplied by owner", h)
        for path in ("/__preview/", "/__preview/results/five", "/admin", "/dashboard"):
            self.assertEqual(c.get(path).status_code, 404)

    def test_route_states_cannot_be_selected_by_query(self):
        c = app.test_client()
        self.assertIn(b"Results unavailable", c.get("/results?state=ready&results_confirmed=1").data)
        self.assertIn(b"Request unavailable", c.get("/processing?state=completed").data)
        self.assertIn(b"Job statistics unavailable", c.get("/analytics?state=zero").data)

    def test_processing_states_require_backend_confirmation(self):
        for state, heading in (("waiting", "Waiting for security checks"), ("queued", "In the queue"),
                ("processing", "Processing your resume"), ("completed", "Processing complete"),
                ("failed", "We could not complete your request"), ("timed-out", "Your request timed out"),
                ("expired", "Your session has expired")):
            self.assertIn(heading, self.render("processing", state=state, processing_confirmed=True))
            self.assertIn("Request unavailable", self.render("processing", state=state))

    def test_results_card_contract_and_limit(self):
        jobs = [dict(title=f"Test record {i}", company="Test employer", location="Test location", score=85.0,
                label="Strong Match", strengths=["<script>test</script>"], gaps=["Not identified in the resume"],
                posting_date=None if i == 1 else "2026-10-01", url="https://example.invalid/job",
                components={"skills": 80, "experience": 90, "education": 100}) for i in range(7)]
        h = self.render("results", state="ready", results_confirmed=True, matches=jobs)
        self.assertEqual(h.count('aria-labelledby="job-'), 5)
        for value in ("85.0%", "Posting date unavailable", "2026-10-01", "https://example.invalid/job", "&lt;script&gt;", "Not identified in the resume"):
            self.assertIn(value, h)
        self.assertNotIn("<script>test", h)
        fewer = self.render("results", state="ready", results_confirmed=True, matches=jobs[:2])
        self.assertIn("fewer than five", fewer)
        self.assertNotIn("Test record", self.render("results", state="ready", matches=jobs))
        jobs[0]["url"] = "javascript:alert(1)"
        self.assertIn("Job link unavailable", self.render("results", state="ready", results_confirmed=True, matches=jobs[:1]))

    def test_result_empty_loading_error_expiry_states(self):
        for state, text in (("empty", "No qualifying matches"), ("no-jobs", "No active job postings"),
                            ("loading", "Finding your results"), ("failed", "We could not load your results"),
                            ("expired", "Your results have expired")):
            self.assertIn(text, self.render("results", state=state, results_confirmed=True, matches=[]))
        self.assertNotIn("No qualifying matches", self.render("results", state="empty"))

    def test_analytics_no_fabricated_defaults(self):
        self.assertIn("Job statistics unavailable", self.render("analytics", state="zero", metrics=[]))
        self.assertIn("Job statistics unavailable", self.render("analytics", state="empty", analytics_confirmed=True))
        zero = self.render("analytics", state="zero", analytics_confirmed=True,
                           active_total=0, last_updated="2026-10-21T12:00:00Z")
        self.assertIn("<dd>0</dd>", zero)
        self.assertIn("There are no active job postings", zero)
        self.assertIn("Counts retrieved at", zero)
        for state, text in (("loading", "Loading job statistics"), ("failed", "Job statistics could not be loaded")):
            self.assertIn(text, self.render("analytics", state=state, analytics_confirmed=True))
        output = self.render("analytics", state="ready", analytics_confirmed=True,
            active_total=2, last_updated="2026-10-21T12:00:00Z",
            category_counts=[{"label":"Reviewed category","count":2}],country_counts=[{"label":"Canada","count":2}],
            metrics=[{"label":"Resume count","value":999}], daily=[{"date":"private","completed":999}])
        self.assertIn("Reviewed category",output)
        self.assertNotIn("Resume count",output)
        self.assertNotIn("Daily processing",output)

    def test_upload_stays_format_check_and_contact_rejects_posts(self):
        c = app.test_client()
        r = c.post("/", data={"resume": (BytesIO(b"%PDF-1.4\n%%EOF"), "test.pdf")})
        self.assertEqual(r.status_code, 503)
        self.assertIn(b"could not be completed", r.data)
        self.assertNotIn("Location", r.headers)
        self.assertNotIn(b"Processing complete", r.data)
        contact = c.get("/contact").get_data(as_text=True)
        for value in ('<fieldset aria-describedby=', 'maxlength="2000"', 'accept=".pdf,.png,.jpg,.jpeg" multiple', 'maximum 5 MB per file'):
            self.assertIn(value, contact)
        self.assertNotIn("Your request has been received", contact)
        with app.test_request_context("/contact"):
            confirmed = render_template("contact.html", receipt={"confirmed": True, "reference": "TEST-RECEIPT"})
            unconfirmed = render_template("contact.html", receipt={"confirmed": False, "reference": "TEST-RECEIPT"})
        self.assertIn("Your request has been received", confirmed)
        self.assertNotIn("Your request has been received", unconfirmed)
        self.assertIn('id="contact-form" data-demo="true"', contact)
        self.assertIn('id="contact-submit" type="submit" disabled', contact)
        self.assertEqual(c.post("/contact", data={"attachment": (BytesIO(b"test"), "test.png")}).status_code, 503)


if __name__ == "__main__":
    unittest.main()
