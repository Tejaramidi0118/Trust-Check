import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from main import app, DIST
import claim_access as access


class DemoTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.auth = {"Authorization": "Bearer test"}
        self.addCleanup(access._recent.clear)

    def claim(self):
        return self.client.post('/verify/claim', data={'text': 'Test claim'}, headers=self.auth)

    @patch('main.verifier.verify')
    def test_missing_session(self, verify):
        self.auth = {}
        self.assertEqual(self.claim().status_code, 401)
        verify.assert_not_called()

    @patch.object(access, '_url', 'https://example.invalid')
    @patch.object(access, '_key', 'test')
    @patch('claim_access.requests.get')
    @patch('main.verifier.verify', return_value={'verdict': 'Unverified'})
    def test_guest_limits_and_invalid_session(self, verify, get):
        get.return_value.status_code = 401
        self.assertEqual(self.claim().status_code, 401)
        get.return_value.status_code = 503
        self.assertEqual(self.claim().status_code, 503)
        get.return_value.status_code = 200
        get.return_value.json.return_value = {'id': 'guest', 'is_anonymous': True}
        self.assertEqual([self.claim().status_code for _ in range(4)], [200, 200, 200, 429])
        self.assertEqual(verify.call_count, 3)

    @unittest.skipUnless((DIST / 'index.html').is_file(), 'Build frontend first')
    def test_spa_and_api(self):
        for route in ['/', '/auth', '/dashboard', '/cases/example', '/analysis/example',
                      '/upload', '/verify-claim', '/reports', '/settings']:
            self.assertIn('id="root"', self.client.get(route).text)
        self.assertEqual(self.client.get('/health').json()['status'], 'ok')
        self.assertEqual(self.client.get('/verify/missing').status_code, 404)
        self.assertEqual(self.client.get('/assets/missing.js').status_code, 404)
        for asset in (DIST / 'assets').glob('*'):
            if not asset.name.startswith('.'):
                self.assertEqual(self.client.get('/assets/' + asset.name).status_code, 200)
