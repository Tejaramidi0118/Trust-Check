import unittest
from unittest.mock import MagicMock, Mock, patch
from evidence_verifier import ClaimVerifier


def response(status=200, html='', headers=None):
    r = MagicMock(status_code=status)
    r.headers = headers or {'Content-Type': 'text/html'}
    r.iter_content.return_value = [html.encode()]
    r.__enter__.return_value = r
    return r


def source(i=0):
    return {'url': f'https://example.com/{i}', 'published_at': None}


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.v = ClaimVerifier()

    def test_gnews_punctuation_operators_and_length(self):
        self.assertEqual(self.v._gnews_query('Chandrayaan-3 soft landing'), '"Chandrayaan-3" soft landing')
        self.assertEqual(self.v._gnews_query('A OR B'), 'A "OR" B')
        query=self.v._gnews_query('a-b ' * 100)
        self.assertLessEqual(len(query),200)
        self.assertEqual(query.count('"') % 2,0)
        self.assertLessEqual(len(self.v._gnews_query('x-'*200)),200)

    def test_reads_later_sources_when_first_five_fail(self):
        text = 'This is the actual article body describing the event with enough detail to assess.'
        replies = [response(403) for _ in range(5)] + [response(html=f'<article><p>{text}</p></article>')]
        with patch.object(self.v, '_public_host', return_value=True), patch('evidence_verifier.requests.get', side_effect=replies):
            rows = self.v._scrape_articles([source(i) for i in range(6)])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['url'], 'https://example.com/5')
        self.assertEqual(rows[0]['content'], text)

    def test_redirect_private_destination_not_fetched(self):
        with patch.object(self.v, '_public_host', side_effect=[True, False]), patch('evidence_verifier.requests.get', return_value=response(302, headers={'Location': 'http://127.0.0.1/secret'})) as get:
            self.assertEqual(self.v._scrape_articles([source()]), [])
            self.assertEqual(get.call_count, 1)

    def test_redirect_loop_is_bounded(self):
        with patch.object(self.v, '_public_host', return_value=True), patch('evidence_verifier.requests.get', return_value=response(302, headers={'Location': '/again'})) as get:
            self.assertEqual(self.v._scrape_articles([source()]), [])
            self.assertEqual(get.call_count, 3)

    def test_jsonld_article_body_and_date(self):
        html = '<script type="application/ld+json">{"@graph":[{"@type":"NewsArticle","articleBody":"The launch was confirmed on Tuesday by the agency in its public report.","datePublished":"2026-01-02"}]}</script>'
        with patch.object(self.v, '_public_host', return_value=True), patch('evidence_verifier.requests.get', return_value=response(html=html)):
            rows = self.v._scrape_articles([source()])
        self.assertIn('Tuesday', rows[0]['content'])
        self.assertEqual(rows[0]['published_at'], '2026-01-02')

    def test_quota_stops_only_current_request(self):
        self.v.groq_key = 'fixture'
        notices = []
        with patch('evidence_verifier.requests.post', return_value=Mock(ok=False, status_code=429)) as post:
            self.assertIsNone(self.v._llm('s', {}, notices))
            self.assertIsNone(self.v._llm('s', {}, notices))
            self.assertEqual(post.call_count, 1)
            self.v._llm('s', {}, [])
            self.assertEqual(post.call_count, 2)

    def test_non_html_not_analyzed(self):
        with patch.object(self.v, '_public_host', return_value=True), patch('evidence_verifier.requests.get', return_value=response(headers={'Content-Type':'application/pdf'})):
            self.assertEqual(self.v._scrape_articles([source()]), [])
