"""Public markup boundaries: no backend/chat submission is introduced."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

from app import app


class Panel(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_panel = False
        self.tags = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if attributes.get('id') == 'assistant-panel':
            self.in_panel = True
        if self.in_panel:
            self.tags.append((tag, attributes))

    def handle_endtag(self, tag):
        if self.in_panel and tag == 'section':
            self.in_panel = False


class AssistantTests(unittest.TestCase):
    def test_shared_panel_has_no_submission_path(self):
        with app.test_client() as client:
            for url in ['/', '/about', '/contact', '/how-it-works', '/faq', '/privacy', '/analytics', '/results', '/processing']:
                with self.subTest(url=url):
                    html = client.get(url).get_data(as_text=True)
                    self.assertEqual(html.count('id="assistant-panel"'), 1)
                    self.assertIn('Chat is not available yet.', html)
                    self.assertEqual(html.count('Hi! How can we help you today?'), 1)
                    self.assertLess(html.index('Hi! How can we help you today?'), html.index('id="assistant-message"'))
                    self.assertIn('src="/static/assistant-avatar.svg" alt=""', html)
                    self.assertIn('aria-controls="assistant-panel"', html)
                    self.assertIn('aria-label="Open Emerald Assistant"', html)
                    launcher = html.split('id="assistant-toggle"', 1)[1].split('</button>', 1)[0]
                    self.assertIn('<svg', launcher)
                    self.assertNotIn('> Chat', launcher)
                    self.assertIn('Chat is not available yet. Messages are not sent.', html)
                    panel = Panel(); panel.feed(html)
                    self.assertFalse(any(tag == 'form' for tag, _ in panel.tags))
                    buttons = [attrs for tag, attrs in panel.tags if tag == 'button']
                    self.assertEqual(len(buttons), 3)
                    self.assertTrue(all(attrs.get('type') == 'button' for attrs in buttons))
                    self.assertIn('disabled', buttons[-1])
                    field = next(attrs for tag, attrs in panel.tags if tag == 'textarea')
                    self.assertNotIn('name', field)
                    self.assertEqual(field['autocomplete'], 'off')
                    self.assertEqual(field['rows'], '1')
                    self.assertEqual(field['aria-label'], 'Ask EMERALD a question')
                    self.assertEqual(field['placeholder'], 'Ask EMERALD a question…')
                    self.assertEqual(buttons[-1]['aria-label'], 'Send message (unavailable)')

    def test_script_has_no_transport_or_persistence(self):
        source = Path('static/assistant.js').read_text()
        for forbidden in ['fetch(', 'XMLHttpRequest', 'WebSocket', 'sendBeacon', 'localStorage', 'sessionStorage', 'console.', '.submit(']:
            self.assertNotIn(forbidden, source)
        with app.test_client() as client:
            with client.get('/static/assistant.js') as response:
                self.assertEqual(response.status_code, 200)
            with client.get('/static/assistant-avatar.svg') as response:
                self.assertEqual(response.status_code, 200)
                self.assertIn('image/svg+xml', response.content_type)


if __name__ == '__main__':
    unittest.main()
