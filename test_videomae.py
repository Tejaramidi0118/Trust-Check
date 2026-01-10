import sys
from transformers import pipeline

def test_videomae():
    model_name = "shylhy/videomae-large-finetuned-deepfake-subset"
    print(f"Attempting to load {model_name}...")
    try:
        # VideoMAE is a standard architecture supported by transformers
        pipe = pipeline("video-classification", model=model_name)
        print("Success! VideoMAE model loaded.")
    except Exception as e:
        print(f"Failed to load VideoMAE: {e}")

if __name__ == "__main__":
    test_videomae()
