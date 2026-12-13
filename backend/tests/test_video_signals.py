import unittest
from video_signals import analyze_video_signals, temporal_signal

class VideoSignalTests(unittest.TestCase):
    def test_unknown_missing_and_invalid_labels_abstain(self):
        for rows in [[], [{'label':'LABEL_0','score':1}], [{'label':'real','score':1}],
                     [{'label':'fake','score':float('nan')},{'label':'real','score':0}],
                     [{'label':'fake','score':.9},{'label':'real','score':.9}]]:
            self.assertIsNone(temporal_signal(rows))

    def test_missing_video_model_cannot_be_replaced_by_frame_or_audio_score(self):
        result=analyze_video_signals('fixture',None,lambda _: {'fake_prob':.01},lambda _: {'fake_prob':.99},'model')
        self.assertIn('error',result)
        self.assertNotIn('fake_prob',result)
        self.assertEqual(result['signals']['audio']['model_score'],.99)

    def test_conflicting_modalities_do_not_override_temporal_signal(self):
        result=analyze_video_signals('fixture',lambda _: [{'label':'real','score':.9},{'label':'fake','score':.1}],lambda _: {'fake_prob':.99},lambda _: {'fake_prob':.99},'model')
        self.assertEqual(result['verdict'],'Uncertain')
        self.assertEqual(result['fake_prob'],.1)
        self.assertNotIn('confidence',result)
        self.assertEqual(result['signals']['frames']['model_score'],.99)

    def test_decoder_errors_remain_unavailable(self):
        def fail(_):raise ValueError('bad video')
        result=analyze_video_signals('fixture',fail,fail,fail,'model')
        self.assertIn('error',result)
        self.assertTrue(all(s['status']=='unavailable' for s in result['signals'].values()))
