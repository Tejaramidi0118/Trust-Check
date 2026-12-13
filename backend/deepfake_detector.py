import torch
from transformers import pipeline, Wav2Vec2ForSequenceClassification, Wav2Vec2FeatureExtractor
from PIL import Image
import cv2
import numpy as np
import librosa
import tempfile
import os

class DeepfakeDetector:
    
    def __init__(self):
        print("Loading Deepfake Detection Models...")
        self.device = 0 if torch.cuda.is_available() else -1
        
        # --- IMAGE MODEL ---
        self.image_model_name = "prithivMLmods/Deep-Fake-Detector-v2-Model"
        try:
            self.image_pipe = pipeline("image-classification", model=self.image_model_name, device=self.device)
            print(f"Image Model loaded: {self.image_model_name}")
        except Exception as e:
            print(f"Error loading Image Model: {e}")
            self.image_pipe = None

        # --- AUDIO MODELS ---
        # 1. Scene Classifier (for Content Awareness) - MIT/AST
        self.scene_model_name = "MIT/ast-finetuned-audioset-10-10-0.4593"
        try:
            self.scene_pipe = pipeline("audio-classification", model=self.scene_model_name, device=self.device)
            print(f"Audio Scene Model loaded: {self.scene_model_name}")
        except Exception as e:
            print(f"Error loading Audio Scene Model ({e}). Content awareness disabled.")
            self.scene_pipe = None

        # 2. Deepfake Detector - HyperMoon
        self.audio_model_name = "HyperMoon/wav2vec2-base-960h-finetuned-deepfake"
        try:
            self.audio_pipe = pipeline("audio-classification", model=self.audio_model_name, device=self.device)
            print(f"Audio Forensics Model loaded: {self.audio_model_name}")
        except Exception as e:
            print(f"Error loading Audio Forensics Model ({e}), falling back to simple features...")
            self.audio_pipe = None

        # 3. AI Music Detector - AI-Music-Detection/ai_music_detection_large_60s
        self.music_model_name = "AI-Music-Detection/ai_music_detection_large_60s"
        try:
            self.music_pipe = pipeline("audio-classification", model=self.music_model_name, device=self.device)
            print(f"AI Music Model loaded: {self.music_model_name}")
        except Exception as e:
            print(f"Error loading AI Music Model ({e}).")
            self.music_pipe = None

        # --- VIDEO MODEL ---
        # SOTA Video Model: VideoMAE (finetuned for deepfakes)
        self.video_model_name = "shylhy/videomae-large-finetuned-deepfake-subset"
        try:
            self.video_pipe = pipeline("video-classification", model=self.video_model_name, device=self.device)
            print(f"Video Model loaded: {self.video_model_name}")
        except Exception as e:
            print(f"Error loading Video Model ({e}). Will use smart frame aggregation.")
            self.video_pipe = None

    def analyze_image(self, image_data: bytes):
        from image_signals import image_signal
        return image_signal(image_data, self.image_pipe, self.image_model_name)

    def analyze_video(self, video_path: str):
        """Report distinct experimental signals without an unvalidated fusion rule."""
        from video_signals import analyze_video_signals
        return analyze_video_signals(video_path, self.video_pipe,
                                     self._analyze_video_frames, self.analyze_audio,
                                     self.video_model_name)

    def _analyze_video_frames(self, video_path: str):
        """Internal method for smart frame analysis."""
        if not self.image_pipe: return {"error": "Image model not loaded"}
        
        fake_probs = []
        try:
            cap = cv2.VideoCapture(video_path)
            frames_analyzed = 0
            max_frames = 30 
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            skip = max(1, total_frames // max_frames)
            
            fake_probs = []
            
            current_frame = 0
            while cap.isOpened() and frames_analyzed < max_frames:
                ret, frame = cap.read()
                if not ret: break
                
                if current_frame % skip == 0:
                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pil_image = Image.fromarray(rgb_frame)
                    
                    results = self.image_pipe(pil_image)
                    f_score = 0.0
                    for res in results:
                        lbl = res['label'].lower()
                        if 'fake' in lbl or 'manipulated' in lbl or lbl == 'label_1':
                            f_score = res['score']
                    fake_probs.append(f_score)
                    frames_analyzed += 1
                    
                current_frame += 1
        except Exception as e:
            print(f"DEBUG: Frame analysis loop error: {e}")
        finally:
            if 'cap' in locals() and cap.isOpened():
                cap.release()
            
        if not fake_probs: return {"error": "No frames extracted"}
            
        max_fake_prob = max(fake_probs)
        avg_fake_prob = sum(fake_probs) / len(fake_probs)
        suspicious_frames = sum(1 for p in fake_probs if p > 0.70)
        
        verdict = "Real"
        confidence = 0.0
        
        if max_fake_prob > 0.90:
            verdict = "Fake"
            confidence = max_fake_prob * 100
        elif suspicious_frames >= 2:
            verdict = "Fake"
            confidence = (sum(p for p in fake_probs if p > 0.70) / suspicious_frames) * 100
        elif avg_fake_prob > 0.65:
            verdict = "Fake"
            confidence = avg_fake_prob * 100
        else:
            real_score = 1.0 - avg_fake_prob
            if real_score > 0.65:
               verdict = "Real"
               confidence = real_score * 100
            else:
               verdict = "Uncertain"
               confidence = max(avg_fake_prob, real_score) * 100

        return {
            "type": "video",
            "verdict": verdict,
            "confidence": round(confidence, 2),
            "fake_prob": round(avg_fake_prob, 4),
            "real_prob": round(1.0 - avg_fake_prob, 4),
            "max_fake_prob": round(max_fake_prob, 4),
            "suspicious_frames": suspicious_frames,
            "frames_analyzed": frames_analyzed,
            "method": "smart_frame_aggregation"
        }

    def analyze_audio(self, audio_path: str):
        """
        Analyzes audio using Content-Aware Pipeline:
        1. Scene Classification (AST): Checks for Music/Singing.
        2. Forensic Analysis (HyperMoon): Checks for Deepfakes (only if not Music).
        """
        if not self.audio_pipe: return {"error": "Audio model not loaded"}
        
        try:
            # FIX: Extract audio to a temporary WAV file first using pydub/ffmpeg
            # librosa often fails on MP4 audio streams directly
            import tempfile
            from pydub import AudioSegment
            
            # Create temp wav path
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_wav:
                wav_path = tmp_wav.name
                
            try:
                # Convert
                with open(audio_path, "rb") as source_audio:
                    audio = AudioSegment.from_file(source_audio)
                audio.export(wav_path, format="wav").close()
                
                # Load converted wav
                speech, sr = librosa.load(wav_path, sr=16000)
            finally:
                if os.path.exists(wav_path):
                     try: os.remove(wav_path)
                     except: pass

            if speech.size == 0 or not np.isfinite(speech).all():
                return {"error": "No usable audio samples were decoded."}
            if float(np.max(np.abs(speech))) < 1e-6:
                return {"error": "Audio is silent or below the usable signal level; authenticity cannot be assessed."}

            # --- STEP 1: CONTENT AWARENESS (Scene Detection) ---
            is_music = False
            scene_label = "Unknown"
            scene_conf = 0.0
            
            if self.scene_pipe:
                try:
                    # Audio Spectrogram Transformer for Scene Classification
                    scene_results = self.scene_pipe(speech)
                    print(f"DEBUG: Audio Scene Results: {scene_results}")
                    
                    # Check top result
                    top_scene = scene_results[0]
                    scene_label = top_scene['label']
                    scene_conf = top_scene['score']
                    
                    # Music-related labels in AudioSet
                    music_labels = ['Music', 'Musical instrument', 'Singing', 'Pop music', 'Rock music', 'Hip hop music']
                    
                    # Check if any top label is music-related
                    for res in scene_results[:2]: # Check top 2
                         if any(m.lower() in res['label'].lower() for m in music_labels):
                             is_music = True
                             scene_label = res['label']
                             break
                except Exception as e:
                    print(f"Scene detection failed: {e}")

            # --- STEP 2: VERDICT LOGIC ---
            
            # If it is Music/Singing, we check for AI GENERATION (Suno/Udio)
            if is_music:
                print(f"Content Analysis: Detected {scene_label}. Switching to AI Music Detector.")
                
                if self.music_pipe:
                    try:
                        music_res = self.music_pipe(speech)
                        print(f"DEBUG: Music Model Results: {music_res}")
                        
                        from audio_signals import audio_signal
                        return audio_signal(music_res, self.music_model_name, music=True)

                    except Exception as e:
                        print(f"Music analysis failed: {e}")
                        return {"error": "Music detector failed", "verdict": "Uncertain"}
                else:
                    return {"error": "Music detector unavailable", "verdict": "Uncertain"}

            # --- STEP 3: DEEPFAKE DETECTION (Speech) ---
            
            results = self.audio_pipe(speech)
            
            from audio_signals import audio_signal
            return audio_signal(results, self.audio_model_name)

        except Exception as e:
            print("Audio decoding or model inference failed.")
            return {"error": "Audio could not be decoded or analyzed.", "verdict": "Uncertain"}
