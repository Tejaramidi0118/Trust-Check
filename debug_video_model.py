import sys
from transformers import pipeline
import traceback

def test_video_model():
    model_name = "DaMsTaR/Detecto-DeepFake_Video_Detector"
    print(f"Attempting to load {model_name}...")
    try:
        pipe = pipeline("video-classification", model=model_name)
        print("Success!")
    except Exception:
        with open("debug_log.txt", "w") as f:
            f.write(traceback.format_exc())
        print("Failed. Error written to debug_log.txt")

if __name__ == "__main__":
    test_video_model()
