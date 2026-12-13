"""Offline checks for the Vercel function and the hosted evidence path."""
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.claim import app, HostedVerifier
from backend import claim_access


class VercelTests(TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.addCleanup(claim_access._recent.clear)

    def test_routes(self):
        self.assertEqual(self.client.get('/api/claim').status_code, 200)
        for route in ['/analyze/public-video', '/bot/whatsapp', '/analyze/frontier']:
            self.assertEqual(self.client.post(route).status_code, 404)
        for text, code in [(' ', 422), ('x'*2001, 422), ('A statement', 401)]:
            self.assertEqual(self.client.post('/api/claim', data={'text':text}).status_code, code)

    @patch.object(claim_access, '_url', 'https://fixture.invalid')
    @patch.object(claim_access, '_key', 'fixture')
    @patch('backend.claim_access.requests.get')
    @patch.object(HostedVerifier, '_search_sources')
    @patch.object(HostedVerifier, '_llm', return_value=None)
    def test_search(self, llm, search, get):
        get.return_value.status_code = 200
        get.return_value.json.return_value = {'id': 'guest'}
        search.return_value = [{'url':'https://example.org/report', 'title':'Test',
                                'snippet':'Sample evidence. '*10, 'published_at':None,
                                'verdict':'not_analyzed'}]
        for expected in [200, 200, 200, 429]:
            response = self.client.post('/api/claim', data={'text':'A statement'},
                                        headers={'Authorization':'Bearer fixture'})
            self.assertEqual(response.status_code, expected)
            if expected == 200:
                data = response.json()
                self.assertNotIn('content', data['sources'][0])
                self.assertIn('excerpts', data['providers'][-1]['message'])
        self.assertEqual(search.call_count, 3)
        self.assertEqual(get.call_count, 4)  # Supabase only, no publisher requests

    def test_timeout_and_insufficient_excerpt(self):
        verifier = HostedVerifier()
        verifier.deadline = 0
        notices = []
        self.assertIsNone(verifier._llm('', {}, notices))
        self.assertTrue(notices)
        self.assertEqual(verifier._scrape_articles([{'snippet':'Title only'}]), [])
