import unittest
from audio_signals import audio_signal

class AudioSignalTests(unittest.TestCase):
    def test_low_and_high_scores_never_claim_authenticity(self):
        for p in (0,.01,.5,.99,1):
            r=audio_signal([{'label':'spoof','score':p},{'label':'bonafide','score':1-p}],'speech')
            self.assertEqual(r['verdict'],'Uncertain')
            self.assertEqual(r['fake_prob'],p)
            self.assertNotIn('confidence',r)

    def test_missing_unknown_nonfinite_duplicate_and_unnormalized_abstain(self):
        for rows in [None,[],[{'label':'LABEL_0','score':1}],
                     [{'label':'real','score':1}],
                     [{'label':'spoof','score':True},{'label':'real','score':0}],
                     [{'label':'spoof','score':float('nan')},{'label':'real','score':0}],
                     [{'label':'spoof','score':.9},{'label':'real','score':.9}],
                     [{'label':'fake','score':.4},{'label':'spoof','score':.4},{'label':'real','score':.2}]]:
            self.assertIn('error',audio_signal(rows,'speech'))

    def test_music_does_not_use_substring_guessing(self):
        self.assertIn('error',audio_signal([{'label':'not-ai-generated','score':1}],'music',music=True))
        r=audio_signal([{'label':'ai-generated','score':.2},{'label':'human-composed','score':.8}],'music',music=True)
        self.assertEqual(r['verdict'],'Uncertain')
        self.assertEqual(r['fake_prob'],.2)
