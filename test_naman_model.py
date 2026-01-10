import sys
from transformers import pipeline

def test_naman_model():
    model_name = "Naman712/Deep-fake-detection"
    print(f"Attempting to load {model_name}...")
    try:
        # Note: transformers pipeline might need 'video-classification' which relies on PyTorch and specific image processors
        pipe = pipeline("video-classification", model=model_name)
        print("Success! Model loaded.")
    except Exception as e:
        print(f"Failed to load Naman712: {e}")

if __name__ == "__main__":
    test_naman_model()
