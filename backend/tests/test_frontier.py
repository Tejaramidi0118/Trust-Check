import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from main import app


class FrontierTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, base_url='http://127.0.0.1:8108')
        self.headers = {'X-TrustCheck': 'image', 'Origin': 'http://127.0.0.1:8108'}

    @patch('frontier.enabled', return_value=False)
    def test_disabled(self, enabled):
        self.assertFalse(self.client.get('/capabilities').json()['frontier'])
        self.assertEqual(self.client.post('/analyze/frontier', headers=self.headers).status_code, 503)

    @patch('frontier.enabled', return_value=True)
    @patch('frontier.classify')
    def test_only_explicit_same_origin_requests(self, classify, enabled):
        classify.return_value = {'label': 'Inconclusive', 'model': 'Frontier'}
        for headers in [{}, {**self.headers, 'Origin': 'https://example.com'}]:
            self.assertEqual(self.client.post('/analyze/frontier', headers=headers).status_code, 403)
        classify.assert_not_called()
        response = self.client.post('/analyze/frontier', headers=self.headers, content=b'fixture')
        self.assertEqual(response.json(), classify.return_value)
        classify.assert_called_once_with(b'fixture')

    @patch('frontier.enabled', return_value=True)
    @patch('frontier.classify', side_effect=RuntimeError('failed'))
    def test_no_prediction_on_failure(self, classify, enabled):
        response = self.client.post('/analyze/frontier', headers=self.headers, content=b'fixture')
        self.assertEqual(response.status_code, 503)
        self.assertNotIn('label', response.json())
