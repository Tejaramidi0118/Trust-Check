"""Actual WAV decoding without model weights or external APIs."""
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock

class AudioInputTests(unittest.TestCase):
    def test_silent_wav_stops_before_inference(self):
        from deepfake_detector import DeepfakeDetector
        detector=DeepfakeDetector.__new__(DeepfakeDetector);detector.audio_pipe=Mock()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'silent.wav'
            with wave.open(str(path),'wb') as wav:
                wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000);wav.writeframes(b'\0\0'*16000)
            result=detector.analyze_audio(str(path))
        self.assertIn('error',result)
        self.assertIn('silent',result['error'])
        detector.audio_pipe.assert_not_called()

    def test_invalid_audio_does_not_return_real_score(self):
        from deepfake_detector import DeepfakeDetector
        detector=DeepfakeDetector.__new__(DeepfakeDetector);detector.audio_pipe=Mock()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'bad.wav';path.write_bytes(b'not audio')
            result=detector.analyze_audio(str(path))
        self.assertIn('error',result)
        self.assertNotIn('fake_prob',result)
        self.assertNotIn('confidence',result)
        detector.audio_pipe.assert_not_called()
