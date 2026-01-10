import librosa
from transformers import pipeline
import numpy as np
import soundfile as sf

def check_labels():
    model_name = "HyperMoon/wav2vec2-base-960h-finetuned-deepfake"
    print(f"Loading {model_name}...")
    pipe = pipeline("audio-classification", model=model_name)
    
    # Create dummy audio
    filename = "debug_audio.wav"
    sr = 16000
    y = np.random.uniform(-1, 1, sr * 2)
    sf.write(filename, y, sr)
    
    # Run
    speech, _ = librosa.load(filename, sr=16000)
    results = pipe(speech)
    
    print("\n--- RAW RESULTS ---")
    print(results)
    print("-------------------\n")

if __name__ == "__main__":
    check_labels()
