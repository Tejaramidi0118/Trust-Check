import sys
import numpy as np
import librosa
from backend.deepfake_detector import DeepfakeDetector

def test_audio():
    detector = DeepfakeDetector()
    print("Models loaded.")
    
    # Create a dummy wav file
    filename = "test_audio.wav"
    import soundfile as sf
    sr = 16000
    y = np.random.uniform(-1, 1, sr * 2) # 2 seconds of white noise
    sf.write(filename, y, sr)
    
    print(f"Created dummy file: {filename}")
    
    try:
        result = detector.analyze_audio(filename)
        print("Analysis Result:", result)
        if "error" not in result:
             print("SUCCESS: Audio analysis ran without ffmpeg error.")
        else:
             print("FAILURE: Error returned:", result['error'])
    except Exception as e:
        print(f"CRASH: {e}")

if __name__ == "__main__":
    test_audio()
