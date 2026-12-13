import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from screening import screening_result
from main import app, get_detector

class ScreeningTests(unittest.TestCase):
    def test_scores_never_become_authenticity_verdicts(self):
        for score in (0, 0.01, 0.5, 0.99, 1):
            result=screening_result({'fake_prob':score,'verdict':'Real','confidence':98},'image')
            self.assertEqual(result['verdict'],'Uncertain')
            self.assertEqual(result['model_score'],score)
            self.assertNotIn('confidence',result)

    def test_video_signals_survive_without_confidence_or_fusion(self):
        result=screening_result({'fake_prob':.1,'signals':{
            'temporal':{'status':'available','model_score':.1},
            'frames':{'status':'available','model_score':.99},
            'audio':{'status':'unavailable','model_score':None}}},'video')
        self.assertEqual(result['verdict'],'Uncertain')
        self.assertEqual(result['model_score'],.1)
        self.assertEqual(result['signals']['frames']['model_score'],.99)
        self.assertNotIn('confidence',result)

    def test_errors_and_missing_scores_are_not_results(self):
        for value in ({'error':'unavailable','fake_prob':0.1},{'verdict':'Real'},{'fake_prob':float('nan')},{'fake_prob':-1},{'fake_prob':1.1},{'fake_prob':True}):
            with self.assertRaises(ValueError): screening_result(value,'audio')

    def test_unavailable_endpoint_does_not_initialize_models(self):
        get_detector.cache_clear()
        with patch.dict('os.environ',{'MEDIA_SCREENING_ENABLED':'false'}):
            client=TestClient(app)
            self.assertEqual(client.get('/capabilities').json()['media_screening'],'unavailable')
            for endpoint, mime in [('visual','image/png'),('image','image/png'),('video','video/mp4'),('audio','audio/wav')]:
                response=client.post('/analyze/'+endpoint,files={'file':('sample',b'fixture',mime)})
                self.assertEqual(response.status_code,503)
                self.assertNotIn('confidence',response.json())
            self.assertEqual(client.post('/analyze/link',data={'url':'https://example.com/test'}).status_code,503)

    def test_inference_failure_returns_unavailable(self):
        with patch('main.get_detector') as get:
            get.return_value.analyze_image.return_value={'error':'decode failed','verdict':'Real'}
            self.assertEqual(TestClient(app).post('/analyze/visual',files={'file':('x.png',b'bad','image/png')}).status_code,503)

    def test_success_preserves_only_experimental_signal(self):
        with patch('main.get_detector') as get:
            get.return_value.analyze_image.return_value={'fake_prob':.99,'verdict':'Fake','confidence':99}
            result=TestClient(app).post('/analyze/visual',files={'file':('x.png',b'fixture','image/png')})
            self.assertEqual(result.status_code,200)
            self.assertEqual(result.json()['verdict'],'Uncertain')
            self.assertEqual(result.json()['model_score'],.99)

    def test_unsupported_mime_rejected(self):
        self.assertEqual(TestClient(app).post('/analyze/visual',files={'file':('x.txt',b'hello','text/plain')}).status_code,415)

if __name__=='__main__': unittest.main()
