import torch
from transformers import pipeline, Wav2Vec2ForSequenceClassification, Wav2Vec2FeatureExtractor
from PIL import Image
import io
import cv2
import numpy as np
import librosa
import tempfile
import os

class DeepfakeDetector:
    # Confidence threshold for calling something "Fake" (reduces false positives)
    FAKE_THRESHOLD = 0.85  # Require 85% confidence to mark as Fake
    
    def __init__(self):
        print("Loading Deepfake Detection Models...")
        self.device = 0 if torch.cuda.is_available() else -1
        
        # --- IMAGE MODEL ---
        # Reverting to prithivMLmods (it detected the fake, whereas dima806 missed it).
        # We rely on the 85% threshold to filter out the false positives.
        self.image_model_name = "prithivMLmods/Deep-Fake-Detector-v2-Model"
        try:
            self.image_pipe = pipeline("image-classification", model=self.image_model_name, device=self.device)
            print(f"Image Model loaded: {self.image_model_name}")
            print(f"Using conservative threshold: {self.FAKE_THRESHOLD * 100}% confidence required for 'Fake' verdict")
        except Exception as e:
            print(f"Error loading Image Model: {e}")
            self.image_pipe = None

        # --- AUDIO MODEL ---
        # Using a model capable of detecting synthetic speech patterns (Spoof detection)
        # Check 'MelodyMachine/Deepfake-audio-detection-V2' or similar on HF
        # For hackathon, we might use a generic audio classifier or a placeholder if model is too heavy
        # Attempting to load a dedicated audio deepfake model
        self.audio_model_name = "MelodyMachine/Deepfake-audio-detection-V2" 
        try:
           # Audio pipeline is tricky with custom models, we'll try generic classification or specialized logic
           # If this specific model fails directly in pipeline, we fall back to a standard architecture
           self.audio_pipe = pipeline("audio-classification", model="MelodyMachine/Deepfake-audio-detection-V2", device=self.device)
           print(f"Audio Model loaded: {self.audio_model_name}")
        except Exception as e:
            print(f"Error loading Audio Model ({e}), falling back to simple features...")
            self.audio_pipe = None

    def analyze_image(self, image_data: bytes):
        """Analyzes a single image."""
        if not self.image_pipe: return {"error": "Image model not loaded"}
        
        try:
            image = Image.open(io.BytesIO(image_data)).convert("RGB")
            results = self.image_pipe(image)
            print(f"DEBUG: Raw Model Results: {results}") # PRINT RAW LABELS
            
            # Parse ['Real', 'Fake'] scores
            fake_score = 0.0
            real_score = 0.0
            
            # Helper to normalize label
            def is_fake(lbl):
                l = lbl.lower()
                return 'fake' in l or 'deepfake' in l or 'manipulated' in l or l == 'label_1' or l == '1'
            
            def is_real(lbl):
                l = lbl.lower()
                return 'real' in l or 'authentic' in l or 'bonafide' in l or l == 'label_0' or l == '0'

            for res in results:
                lbl = res['label']
                if is_fake(lbl): fake_score = max(fake_score, res['score'])
                elif is_real(lbl): real_score = max(real_score, res['score'])
            
            print(f"DEBUG: Parsed Scores -> Fake: {fake_score}, Real: {real_score}")

            # Fallback if labels didn't match typical names
            verdict = "Unknown"
            confidence = 0.0
            
            if fake_score > 0 or real_score > 0:
                # Apply conservative threshold to reduce false positives
                if fake_score >= self.FAKE_THRESHOLD:
                    verdict = "Fake"
                    confidence = fake_score * 100
                    if real_score == 0: real_score = 1.0 - fake_score
                elif real_score >= self.FAKE_THRESHOLD:
                    verdict = "Real"
                    confidence = real_score * 100
                    if fake_score == 0: fake_score = 1.0 - real_score
                else:
                    # Neither side is confident enough - mark as Uncertain
                    verdict = "Uncertain"
                    confidence = max(fake_score, real_score) * 100
                    print(f"THRESHOLD: Neither score exceeds {self.FAKE_THRESHOLD} - marking as Uncertain")
            else:
                 # No keyword match, take the top one
                 # This avoids "0% Real"
                 if results:
                    top = max(results, key=lambda x: x['score'])
                    verdict = top['label'] # Return raw label
                    confidence = top['score'] * 100
                    # Heuristic for unknown labels:
                    # If label looks like "Fake" class (often index 1), assume fake
                    if is_fake(verdict): 
                        verdict = "Fake"
                        fake_score = top['score']
                        real_score = 1 - top['score']
                    elif is_real(verdict):
                        verdict = "Real"
                        real_score = top['score']
                        fake_score = 1 - top['score']
                    else:
                        # Just treat as "Uncertain" but return high confidence in that label
                        # pass raw
                        pass

            # Final clean up of numbers
            confidence = float(confidence)
            fake_score = float(fake_score)
            real_score = float(real_score)
            
            # Normalize to 0-100 range validation
            confidence = max(0.0, min(100.0, confidence))

            return {
                "type": "image",
                "verdict": verdict,
                "confidence": round(confidence, 2),
                "fake_prob": round(fake_score, 4),
                "real_prob": round(real_score, 4),
                "details": results
            }
        except Exception as e:
            return {"error": str(e)}

    def analyze_video(self, video_path: str):
        """Extracts frames and averages image scores."""
        if not self.image_pipe: return {"error": "Image model not loaded (needed for video)"}
        
        try:
            cap = cv2.VideoCapture(video_path)
            frames = []
            frame_count = 0
            max_frames = 10  # Analyze max 10 frames to save time
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            skip = max(1, total_frames // max_frames)
            
            fake_probs = []
            
            while cap.isOpened() and len(frames) < max_frames:
                ret, frame = cap.read()
                if not ret: break
                
                if frame_count % skip == 0:
                    # Convert BGR (OpenCV) to RGB (PIL)
                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pil_image = Image.fromarray(rgb_frame)
                    
                    # Run inference on frame
                    results = self.image_pipe(pil_image)
                    f_score = 0.0
                    for res in results:
                        if 'fake' in res['label'].lower(): f_score = res['score']
                    fake_probs.append(f_score)
                    
                frame_count += 1
            cap.release()
            
            if not fake_probs: return {"error": "No frames extracted"}
            
            avg_fake_prob = sum(fake_probs) / len(fake_probs)
            avg_real_prob = 1.0 - avg_fake_prob
            
            return {
                "type": "video",
                "verdict": "Fake" if avg_fake_prob > 0.5 else "Real",
                "confidence": max(avg_fake_prob, avg_real_prob) * 100,
                "fake_prob": avg_fake_prob,
                "real_prob": avg_real_prob,
                "frames_analyzed": len(fake_probs)
            }
        except Exception as e:
            return {"error": str(e)}

    def analyze_audio(self, audio_path: str):
        """Analyzes audio for synthesis traces."""
        if self.audio_pipe:
            # Use Hugging Face Pipeline
            try:
                # Pipeline usually expects path usually
                results = self.audio_pipe(audio_path)
                # Parse results specific to the model labels
                # Example labels: "bonafide" vs "spoof" or "real" vs "fake"
                fake_score = 0.0
                for res in results:
                    lbl = res['label'].lower()
                    if 'fake' in lbl or 'spoof' in lbl: fake_score = res['score']
                
                real_score = 1.0 - fake_score
                return {
                    "type": "audio",
                    "verdict": "Fake" if fake_score > 0.5 else "Real",
                    "confidence": max(fake_score, real_score) * 100,
                    "fake_prob": fake_score,
                    "real_prob": real_score
                }
            except Exception as e:
                print(f"HF Audio inference failed: {e}")
        
        # Fallback: Simple spectral analysis (Heuristic)
        # Real speech often has more variance in pitch/tone than simple TTS
        try:
            y, sr = librosa.load(audio_path, duration=10) # check first 10s
            # Feature: Zero Crossing Rate & Spectral Rolloff
            zcr = librosa.feature.zero_crossing_rate(y).mean()
            # Very heuristic: Simple TTS sometimes has unnatural zcr/flatness
            # For hackathon, just return "Uncertain" if model is missing to avoid False Positives
            return {
                "type": "audio",
                "verdict": "Uncertain (Model missing)",
                "confidence": 50,
                "fake_prob": 0.5,
                "real_prob": 0.5
            }
        except Exception as e:
            return {"error": str(e)}
