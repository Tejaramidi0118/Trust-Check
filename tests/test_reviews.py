"""Provider contracts and evidence coverage without live credentials."""
import json
import os
from unittest import TestCase
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from api.claim import HostedVerifier
from api.youtube import app
from backend import youtube_review


class ArticleTests(TestCase):
    def test_same_url_keeps_extracted_text_and_counts_once(self):
        url = 'https://example.org/story'
        article = 'Introduction. ' * 680 + 'The landing was on July 20.'
        news = Mock(ok=True)
        news.json.return_value = {'articles': [{'url':url, 'title':'Short result'}]}
        web = Mock(ok=True)
        web.json.return_value = {'results': [{'url':url, 'raw_content':article}]}

        def llm(system, payload, notices):
            if 'sources' not in payload:
                return None
            self.assertTrue(any('July 20' in t for t in payload['sources'][0]['passages']))
            return {'source_1':dict(verdict='SUPPORTS',quote='on July 20',same_context=True,reason='Date stated')}
        with patch.dict(os.environ, {'GNEWS_API_KEY':'fixture','TAVILY_API_KEY':'fixture'}), \
             patch('backend.evidence_verifier.requests.get',return_value=news), \
             patch('backend.evidence_verifier.requests.post',return_value=web) as post, \
             patch.object(HostedVerifier,'_llm',side_effect=llm):
            result = HostedVerifier().verify('The landing was on July 20')
        self.assertTrue(post.call_args.kwargs['json']['include_raw_content'])
        self.assertEqual(post.call_args.kwargs['json']['search_depth'], 'basic')
        self.assertEqual(result['evidence_counts']['supports'],1)
        self.assertEqual(len(result['sources']),1)
        self.assertIn('selected passages',result['sources'][0]['coverage'])
        self.assertNotIn('Introduction.',json.dumps(result))

    def test_unknown_keys_and_bad_assessments_discarded(self):
        verifier = HostedVerifier()
        articles = [dict(content='First statement here. Second statement here.')]
        yes = dict(verdict='SUPPORTS',reason='First',same_context=True,quote='First statement')
        for rows in [{'source_2':yes},{'source_1':[]},{'source_1':dict(yes,verdict='UNKNOWN')}]:
            with patch.object(verifier,'_llm',return_value=rows):
                self.assertEqual(verifier._review_sections('Check',articles,[]),[])
        with patch.object(verifier,'_llm',return_value={'source_1':yes,'source_2':yes}):
            self.assertEqual(len(verifier._review_sections('Check',articles,[])),1)

    def test_schema_requires_each_source_and_disallows_unlisted_keys(self):
        fmt = HostedVerifier._review_format([{'id':1},{'id':2}])
        self.assertTrue(fmt['json_schema']['strict'])
        schema=fmt['json_schema']['schema']
        self.assertEqual(schema['required'],['source_1','source_2'])
        self.assertFalse(schema['additionalProperties'])

    def test_quota_stops_further_requests(self):
        verifier = HostedVerifier()
        verifier.groq_key = 'fixture'
        notices = []
        with patch('backend.evidence_verifier.requests.post', return_value=Mock(ok=False,status_code=429)) as post:
            for _ in range(2):
                self.assertIsNone(verifier._llm('example',{},notices))
            post.assert_called_once()

    def test_budget_for_dense_text(self):
        verifier = HostedVerifier()
        verifier.groq_key = 'fixture'
        with patch('backend.evidence_verifier.requests.post') as post:
            verifier._llm('example',{'claim':'🌒'*2000},[])
            post.assert_not_called()
        self.assertLessEqual(sum(len(p.encode()) for p in verifier._passages('check', '🪐'*9000,720)),720)

    def test_total_budget(self):
        verifier=HostedVerifier()
        articles = [dict(title='Example', published_at=None,content='x'*50000)]*5
        with patch.object(verifier,'_llm',return_value=None) as model:
            self.assertEqual(verifier._review_sections('Check',articles,[]),[])
            model.assert_called_once()
            self.assertEqual(len(model.call_args.args[1]["sources"]),5)


class YouTubeTests(TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_requires_session_and_canonical_id(self):
        with patch.object(youtube_review.requests,'post') as post:
            for value,code in [('https://example.org',422),('abc/def',422),('9hE5-98ZeCg',401)]:
                self.assertEqual(self.client.post('/api/youtube',data={'video_id':value}).status_code,code)
            post.assert_not_called()

    @patch.dict(os.environ, {'GEMINI_API_KEY':'fixture'})
    @patch.object(youtube_review,'authorize_claim')
    @patch.object(youtube_review.requests,'post')
    def test_response_validation(self,post,auth):
        data={'video_id':'9hE5-98ZeCg'}
        for status,expected in [(429,429),(403,502),(404,422),(200,502)]:
            post.return_value.status_code=status
            post.return_value.json.return_value={'unexpected':'fixture'}
            response=self.client.post('/api/youtube',data=data)
            self.assertEqual(response.status_code,expected)
            self.assertNotIn('fixture',response.text)
        part=post.call_args.kwargs['json']['contents'][0]['parts'][0]
        self.assertEqual(part['fileData']['fileUri'],'https://www.youtube.com/watch?v=9hE5-98ZeCg')
        self.assertEqual(part['videoMetadata']['endOffset'],'60s')
