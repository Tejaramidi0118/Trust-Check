import sys
import os
sys.path.append("backend")

from deepfake_detector import DeepfakeDetector
import torch

def test_models():
    print("Initializing DeepfakeDetector...")
    try:
        detector = DeepfakeDetector()
    except Exception as e:
        print(f"Failed to init detector: {e}")
        return

    print("\n--- Testing Audio Model Loading ---")
    if detector.audio_pipe:
        print(f"Audio model loaded successfully: {detector.audio_model_name}")
    else:
        print("Audio model failed to load.")

    print("\n--- Testing Video Model Loading ---")
    if detector.video_pipe:
        print(f"Video model loaded successfully as pipeline: {detector.video_model_name}")
    else:
        print("Video model failed to load as pipeline. Will use frame fallback.")

    print("\n--- Testing Image Model Loading ---")
    if detector.image_pipe:
        print(f"Image model loaded successfully: {detector.image_model_name}")
    else:
        print("Image model failed to load.")

if __name__ == "__main__":
    test_models()
