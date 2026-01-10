import requests
import os

BASE_URL = "http://localhost:8000"

def test_endpoint(endpoint, file_path, file_type):
    print(f"Testing {endpoint} with {file_path}...")
    if not os.path.exists(file_path):
        print(f"File {file_path} not found. Skipping.")
        return

    try:
        with open(file_path, "rb") as f:
            files = {"file": (os.path.basename(file_path), f, file_type)}
            response = requests.post(f"{BASE_URL}{endpoint}", files=files)
            
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print("Response:", response.json())
        else:
            print("Error:", response.text)
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    # Create dummy files if they don't exist
    if not os.path.exists("test_audio.wav"):
        with open("test_audio.wav", "wb") as f: f.write(b"RIFF....WAVEfmt ....data....") # corrupted but exists
        
    if not os.path.exists("test_video.mp4"):
        with open("test_video.mp4", "wb") as f: f.write(b"....ftypisom....") 

    if not os.path.exists("test_image.jpg"):
        with open("test_image.jpg", "wb") as f: f.write(b"\xFF\xD8\xFF\xE0....")

    print("--- Checking Endpoints ---")
    test_endpoint("/analyze/audio", "test_audio.wav", "audio/wav")
    test_endpoint("/analyze/video", "test_video.mp4", "video/mp4")
    test_endpoint("/analyze/image", "test_image.jpg", "image/jpeg")
