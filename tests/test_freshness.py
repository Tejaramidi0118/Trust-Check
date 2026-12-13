from datetime import date
from unittest import TestCase
from unittest.mock import Mock, patch
import os

from api.claim import HostedVerifier
from api.youtube import app
from backend.evidence_verifier import event_day, publication_day
from fastapi.testclient import TestClient


class FreshnessTests(TestCase):
    def test_dates(self):
        day = date(2026, 12, 13)
        for term in ['13th Dec 2026', 'December 13, 2026', '2026-12-13', 'today']:
            self.assertEqual(event_day(term, day), day)
        self.assertEqual(event_day('yesterday', day), date(2026, 12, 12))
        self.assertIsNone(event_day('31 February 2026', day))
        self.assertIsNone(event_day('2025-01-01 to 2026-01-01', day))
        self.assertIsNone(publication_day('unknown'))
        self.assertEqual(publication_day('Sun, 13 Dec 2026 09:23:39 GMT'), day)

    def test_constraints_survive_search_planning(self):
        verifier = HostedVerifier()
        with patch.object(verifier, '_llm', return_value={'query':'Kohli century India 2026'}):
            q = verifier._prepare_claim('Virat Kohli hit a century vs India', [])[0]
            self.assertIn('vs India', q)
            self.assertNotIn('2026', q)
            self.assertIn('13th Dec 2026', verifier._prepare_claim('Virat hits a century on 13th Dec 2026', [])[0])
            self.assertNotIn('2026', verifier._prepare_claim('India won the trophy', [])[0])

    def test_filter_and_order(self):
        news = Mock(ok=True)
        news.json.return_value = {'articles':[]}
        web = Mock(ok=True)
        web.json.return_value = {'results':[
            {'url':f'https://example.org/{i}', 'published_date':day}
            for i,day in enumerate(['2025-12-09',None,'2025-12-13','2025-12-16','2025-12-21'])]}
        with patch.dict(os.environ, GNEWS_API_KEY='fixture', TAVILY_API_KEY='fixture'), \
                patch('backend.evidence_verifier.requests.get', return_value=news) as get, \
                patch('backend.evidence_verifier.requests.post', return_value=web) as post:
            rows = HostedVerifier()._search_sources('Virat Kohli 13 December 2025', [], date(2025,12,13), date(2025,12,16))
        self.assertEqual([r['published_at'] for r in rows], ['2025-12-16','2025-12-13'])
        self.assertEqual(get.call_args.kwargs['params']['q'], 'Virat Kohli')
        self.assertEqual(post.call_args.kwargs['json']['topic'], 'news')
        self.assertEqual(post.call_count, 1)

    def test_availability_does_not_expose_key(self):
        with TestClient(app) as client:
            for value in ['', 'fixture']:
                with patch.dict(os.environ, GEMINI_API_KEY=value):
                    self.assertEqual(client.get('/api/youtube').json(), {'enabled': bool(value)})
