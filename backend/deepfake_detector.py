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
            print(f"DEBUG: Raw Model Results: {results}") 
            
            fake_score = 0.0
            real_score = 0.0
            
            for res in results:
                if res['label'] == 'Fake':
                    fake_score = res['score']
                elif res['label'] == 'Real':
                    real_score = res['score']
            
            verdict = "Fake" if fake_score > self.FAKE_THRESHOLD else "Real"
            confidence = max(fake_score, real_score) * 100
            
            return {
                "verdict": verdict,
                "confidence": round(confidence, 2),
                "fake_prob": round(fake_score, 4),
                "real_prob": round(real_score, 4),
                "reasoning": f"Model detected {verdict} patterns with {confidence:.1f}% confidence."
            }
        except Exception as e:
            print(f"Analysis failed: {e}")
            return {"error": str(e)}

    def analyze_video(self, video_path: str):
        """Standard VideoMAE + Frame Average Ensemble"""
        print(f"Analyzing video: {video_path}")
        
        video_mae_score = 0.0
        
        if self.video_pipe:
            try:
                results = self.video_pipe(video_path)
                print(f"VideoMAE Results: {results}") 
                for res in results:
                    lbl = res['label'].lower()
                    if 'fake' in lbl or 'manipulated' in lbl:
                        video_mae_score = res['score']
                    elif 'real' in lbl or 'original' in lbl:
                        if res['score'] > 0.5: video_mae_score = 1.0 - res['score']
            except Exception as e:
                print(f"VideoMAE failed: {e}")
        
        frame_results = self._analyze_video_frames(video_path)
        frame_fake_prob = frame_results.get("fake_prob", 0.0)

        final_fake_prob = 0.0
        logic_used = "Ensemble Average"

        # Veto if VideoMAE says Real with extremely high confidence
        if video_mae_score < 0.10 and self.video_pipe: 
            final_fake_prob = video_mae_score
            logic_used = "VideoMAE Veto (High Confidence Real)"
        elif video_mae_score > 0.60:
            final_fake_prob = video_mae_score
            logic_used = "VideoMAE Detection"
        elif frame_fake_prob > 0.85:
            final_fake_prob = frame_fake_prob
            logic_used = "Frame Analysis Override"
        else:
            if not self.video_pipe or video_mae_score == 0.0:
                 final_fake_prob = frame_fake_prob
                 logic_used = "Frame Analysis Only"
            else:
                final_fake_prob = (video_mae_score + frame_fake_prob) / 2
                logic_used = "Weighted Average"

        verdict = "Fake" if final_fake_prob > 0.50 else "Real"
        confidence = final_fake_prob if verdict == "Fake" else (1.0 - final_fake_prob)
        
        return {
            "verdict": verdict,
            "confidence": round(confidence * 100, 2),
            "fake_prob": round(final_fake_prob, 4),
            "real_prob": round(1.0 - final_fake_prob, 4),
            "media_type": "video",
            "method": logic_used,
            "details": {
                "video_mae_prob": round(video_mae_score, 4),
                "frame_analysis_prob": round(frame_fake_prob, 4),
                "frame_details": frame_results.get("details", [])
            }
        }

    def _analyze_video_frames(self, video_path):
        cap = cv2.VideoCapture(video_path)
        frames = []
        frame_count = 0
        max_frames = 30 
        
        try:
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            skip = max(1, total_frames // max_frames)
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret: break
                if frame_count % skip == 0: frames.append(frame)
                frame_count += 1
                if len(frames) >= max_frames: break
        finally:
            cap.release()
            
        if not frames: return {"fake_prob": 0.0, "details": []}

        fake_scores = []
        details = []

        for i, frame in enumerate(frames):
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(rgb_frame)
            if self.image_pipe:
                res = self.image_pipe(pil_image)
                f_score = 0.0
                for r in res:
                    if r['label'] == 'Fake': f_score = r['score']
                fake_scores.append(f_score)
                details.append({"frame": i, "fake_score": round(f_score, 2)})

        if not fake_scores: return {"fake_prob": 0.0, "details": []}
        
        max_fake = max(fake_scores)
        avg_fake = sum(fake_scores) / len(fake_scores)
        count_high_fake = sum(1 for s in fake_scores if s > 0.7)
        
        final_prob = avg_fake
        if max_fake > 0.95: final_prob = max(final_prob, 0.95)
        elif count_high_fake > 3: final_prob = max(final_prob, 0.80)

        return {"fake_prob": final_prob, "details": details}

    def analyze_audio(self, audio_path: str):
        """
        3-Stage Audio Pipeline:
        1. Context Awareness (Speech vs Music).
        2. If Music -> AI Music Detection (Suno/Udio).
        3. If Speech -> Deepfake Voice Detection.
        """
        if not self.audio_pipe: return {"error": "Audio model not loaded"}
        
        try:
            # 1. Load Audio
            speech, sr = librosa.load(audio_path, sr=16000)
            
            # --- STAGE 1: CONTEXT AWARENESS ---
            is_music = False
            scene_label = "Unknown"
            
            if self.scene_pipe:
                try:
                    # Pass numpy array 'speech' and sampling_rate
                    scene_results = self.scene_pipe(speech, sampling_rate=sr)
                    print(f"DEBUG: Scene Detector: {scene_results[:2]}")
                    
                    music_keywords = ['music', 'singing', 'instrument', 'song', 'guitar', 'piano', 'band', 'orchestra']
                    
                    top_res = scene_results[0]
                    scene_label = top_res['label']
                    
                    for res in scene_results[:3]: # Check top 3
                        if any(k in res['label'].lower() for k in music_keywords):
                            is_music = True
                            scene_label = res['label']
                            break
                            
                except Exception as e:
                    print(f"Scene detection error: {e}")

            # --- STAGE 2: AI MUSIC DETECTION (If Music) ---
            if is_music:
                print(f"Context: Music detected ({scene_label}). Routing to AI Music Specialist.")
                
                if self.music_pipe:
                    try:
                        # Pass numpy array 'speech' and sampling_rate
                        music_res = self.music_pipe(speech, sampling_rate=sr)
                        print(f"DEBUG: AI Music Detector: {music_res}")
                        
                        ai_score = 0.0
                        human_score = 0.0
                        
                        # Model: AI-Music-Detection/ai_music_detection_large_60s
                        # Returns [{'label': 'ai', 'score': ...}, {'label': 'human', 'score': ...}] usually
                        
                        for res in music_res:
                            lbl = res['label'].lower()
                            if 'ai' in lbl or 'generated' in lbl or 'fake' in lbl or 'syn' in lbl:
                                ai_score = res['score']
                            else:
                                human_score = res['score']
                        
                        # If labels are different (e.g. '0' vs '1'), we rely on printing debug to fix next time if needed.
                        # But standard is usually clear.
                        if ai_score == 0 and human_score == 0 and len(music_res) > 0:
                             # Fallback logic if labels are obscure
                             top_label = music_res[0]['label']
                             if 'ai' in top_label.lower(): ai_score = music_res[0]['score']
                             else: human_score = music_res[0]['score']

                        verdict = "Fake" if ai_score > 0.5 else "Real"
                        conf = max(ai_score, human_score) * 100
                        
                        return {
                            "verdict": verdict,
                            "confidence": round(conf, 2),
                            "fake_prob": round(ai_score, 4),
                            "real_prob": round(human_score, 4),
                            "model": "AI-Music-Detector",
                            "note": f"Analyzed as {scene_label}. {verdict} Music detected."
                        }
                    except Exception as e:
                        print(f"AI Music detection failed: {e}")
                        return {"verdict": "Real", "confidence": 90.0, "note": "Music detected (AI Check failed)."}
                else:
                    return {"verdict": "Real", "confidence": 95.0, "note": "Music detected (Skipped AI Check)."}

            # --- STAGE 3: VOICE DEEPFAKE DETECTION (If Speech) ---
            results = self.audio_pipe(speech)
            
            fake_score = 0.0
            real_score = 0.0
            
            for res in results:
                lbl = res['label'].lower()
                if 'fake' in lbl or 'spoof' in lbl:
                    fake_score = max(fake_score, res['score'])
                elif 'real' in lbl or 'bonafide' in lbl:
                    real_score = max(real_score, res['score'])
            
            if fake_score == 0 and real_score > 0: fake_score = 1.0 - real_score
            elif real_score == 0 and fake_score > 0: real_score = 1.0 - fake_score

            # --- HYPER-CONSERVATIVE SPEECH THRESHOLD ---
            verdict = "Real"
            if fake_score > 0.95:
                verdict = "Fake"
            elif fake_score > 0.60:
                verdict = "Uncertain" 
            
            if verdict == "Uncertain":
                confidence = 50.0
            else:
                confidence = max(fake_score, real_score) * 100

            return {
                "verdict": verdict,
                "confidence": round(confidence, 2),
                "fake_prob": round(fake_score, 4),
                "real_prob": round(real_score, 4),
                "model": "HyperMoon-Forensics",
                "note": "Speech analysis. High certainty required for Fake."
            }

        except Exception as e:
            print(f"Audio analysis failed: {e}")
            return {"error": str(e), "verdict": "Uncertain", "confidence": 0}
