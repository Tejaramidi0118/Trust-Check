import sys
from transformers import pipeline

def test_videomae_loading():
    print("Testing VideoMAE loading...")
    try:
        pipe = pipeline("video-classification", model="shylhy/videomae-large-finetuned-deepfake-subset")
        print("VideoMAE loaded successfully.")
    except Exception as e:
        print(f"VideoMAE failed to load: {e}")

if __name__ == "__main__":
    test_videomae_loading()
