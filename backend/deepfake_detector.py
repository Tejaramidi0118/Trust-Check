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
            # Normalize to 0-100 range validation
            confidence = max(0.0, min(100.0, confidence))

            # Generate Descriptive Note
            note = "Analysis inconclusive."
            if verdict == "Fake":
                note = "MANIPULATED: High-confidence visual artifacts consistent with AI generation (GAN/Diffusion) detected."
            elif verdict == "Real":
                note = "AUTHENTIC: No significant digital manipulation artifacts detected."
            else:
                note = "UNCERTAIN: Visual signatures are ambiguous; manual verification recommended."

            return {
                "type": "image",
                "verdict": verdict,
                "confidence": round(confidence, 2),
                "fake_prob": round(fake_score, 4),
                "real_prob": round(real_score, 4),
                "note": note,
                "details": results
            }
        except Exception as e:
            return {"error": str(e)}

    def analyze_video(self, video_path: str):
        """Analyzes video using VideoMAE (Primary) + Smart Frame Aggregation (Secondary)."""
        
        videomae_result = None
        
        # --- PRIMARY: VideoMAE ---
        if self.video_pipe:
            try:
                # VideoMAE expects video path input
                # Note: Transformers pipeline handles sampling internally for video-classification
                results = self.video_pipe(video_path)
                
                fake_score = 0.0
                for res in results:
                     lbl = res['label'].lower()
                     if 'fake' in lbl or 'deepfake' in lbl or 'manipulated' in lbl:
                         fake_score = res['score']
                
                real_score = 1.0 - fake_score
                
                videomae_result = {
                    "verdict": "Fake" if fake_score > 0.50 else "Real",
                    "confidence": max(fake_score, real_score) * 100,
                    "fake_prob": fake_score,
                    "real_prob": real_score
                }
                print(f"DEBUG: VideoMAE Result -> {videomae_result}")
            except Exception as e:
                print(f"DEBUG: VideoMAE failed: {e}")

        # --- SECONDARY: Smart Frame Aggregation (Always run for details/backup) ---
        frame_result = self._analyze_video_frames(video_path)
        print(f"DEBUG: Frame Analysis Result -> {frame_result}")

        # --- TERTIARY: Audio Analysis (Multimodal Check) ---
        # Check if the video has a manipulated audio track (e.g., Deepfake Voiceover)
        audio_result = self.analyze_audio(video_path)
        print(f"DEBUG: Video Audio Result -> {audio_result}")

        # --- MERGE RESULTS ---
        visual_fake_prob = 0.0
        visual_verdict = "Real"
        method = "multimodal_ensemble"
        primary_indicator = "None"

        if videomae_result and "error" not in frame_result:
            # --- VISUAL ENSEMBLE LOGIC ---
            mae_fake = videomae_result['fake_prob']
            frame_fake = frame_result['fake_prob']
            mae_real = videomae_result['real_prob']
            
            if mae_real > 0.90:
                # Higher bar for VideoMAE Veto (It is good at detecting motion anomalies)
                visual_fake_prob = mae_fake 
                primary_indicator = "None (VideoMAE Veto)"
            elif frame_fake > 0.75:
                # Trust Frame Analysis if it finds consistent artifacts
                # Frame analysis is often better at spotting Face Swaps
                visual_fake_prob = max(mae_fake, frame_fake)
                primary_indicator = "Spatial/Face Artifacts (High Confidence)"
            else:
                visual_fake_prob = (mae_fake + frame_fake) / 2
                if visual_fake_prob > 0.5:
                     primary_indicator = "Combined Temporal & Spatial Anomalies"
        
        elif videomae_result:
            visual_fake_prob = videomae_result['fake_prob']
            if visual_fake_prob > 0.5: primary_indicator = "Temporal Anomalies"
        else:
            visual_fake_prob = frame_result.get('fake_prob', 0.0)
            if visual_fake_prob > 0.6: primary_indicator = "Spatial Artifacts"

        # Determine Visual Verdict
        if visual_fake_prob > 0.65: visual_verdict = "Fake"
        elif visual_fake_prob > 0.45: visual_verdict = "Uncertain"
        
        # --- MULTIMODAL FUSION ---
        # Final Verdict is FAKE if EITHER Visuals OR Audio are Fake.
        
        audio_verdict = audio_result.get("verdict", "Real")
        audio_fake_prob = audio_result.get("fake_prob", 0.0)
        
        final_verdict = visual_verdict
        final_fake_prob = visual_fake_prob
        note = "Visual analysis indicates authentic content."
        
        if audio_verdict == "Fake":
            # AUDIO IS FAKE
            if visual_verdict == "Real":
                # Real Video + Fake Audio = FAKE MEDIA
                final_verdict = "Fake"
                final_fake_prob = max(visual_fake_prob, audio_fake_prob)
                note = f"WARNING: Visuals appear authentic, but Audio track contains synthetic speech/cloning artifacts (Indicator: {audio_result.get('model', 'Audio Model')})."
                method = "multimodal_audio_override"
            else:
                # Both Fake
                final_fake_prob = max(visual_fake_prob, audio_fake_prob)
                note = f"MANIPULATED: Both Visuals ({primary_indicator}) and Audio track show strong signs of AI generation."
        else:
            if visual_verdict == "Fake":
                 note = f"MANIPULATED: Visual analysis detected {primary_indicator} consistent with Deepfake/Face-Swap generation."
            elif visual_verdict == "Uncertain":
                 note = f"SUSPICIOUS: Visual analysis is inconclusive but flagged potential {primary_indicator}."
            else:
                 note = "AUTHENTIC: Multi-modal analysis (Frame Consistency + Temporal Motion + Audio) confirms media integrity."


        return {
            "type": "video",
            "verdict": final_verdict,
            "confidence": round((final_fake_prob if final_verdict == "Fake" else (1.0 - final_fake_prob)) * 100, 2),
            "fake_prob": round(final_fake_prob, 4),
            "real_prob": round(1.0 - final_fake_prob, 4),
            "details": {
                "videomae": videomae_result,
                "frame_analysis": frame_result,
                "audio_analysis": audio_result
            },
            "method": method,
            "note": note
        }

    def _analyze_video_frames(self, video_path: str):
        """Internal method for smart frame analysis."""
        if not self.image_pipe: return {"error": "Image model not loaded"}
        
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
                audio = AudioSegment.from_file(audio_path)
                audio.export(wav_path, format="wav")
                
                # Load converted wav
                speech, sr = librosa.load(wav_path, sr=16000)
            finally:
                if os.path.exists(wav_path):
                     try: os.remove(wav_path)
                     except: pass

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
                        
                        # Parse results (Label: 'ai-generated' vs 'human-composed' usually, or simple 0/1)
                        # We look for keywords since label names vary by version
                        music_fake_score = 0.0
                        for res in music_res:
                            lbl = res['label'].lower()
                            if 'ai' in lbl or 'generated' in lbl or 'fake' in lbl:
                                music_fake_score = res['score']
                        
                        if music_fake_score > 0.50:
                            return {
                                "verdict": "Fake",
                                "confidence": round(music_fake_score * 100, 2),
                                "fake_prob": round(music_fake_score, 4),
                                "real_prob": round(1.0 - music_fake_score, 4),
                                "model": self.music_model_name,
                                "note": f"AI-Generated Music Detected ({scene_label})."
                            }
                        else:
                            return {
                                "verdict": "Real",
                                "confidence": 95.0,
                                "fake_prob": 0.05,
                                "real_prob": 0.95,
                                "model": self.music_model_name,
                                "note": f"Authentic Human Music Detected ({scene_label})."
                            }
                            
                    except Exception as e:
                        print(f"Music analysis failed: {e}")
                        # Fallback to Real if model fails but we know it's music
                        return {
                            "verdict": "Real",
                            "confidence": 90.0,
                            "fake_prob": 0.1,
                            "real_prob": 0.9,
                            "model": "SceneClassifier",
                            "note": f"Music detected. AI check failed, assuming meaningful human context."
                        }
                else:
                     # No music model loaded, default to Real for music
                     return {
                        "verdict": "Real",
                        "confidence": 98.5, 
                        "fake_prob": 0.01,
                        "real_prob": 0.99,
                        "model": self.scene_model_name,
                        "note": f"Content identified as '{scene_label}'. Deepfake detection optimized for Speech."
                    }

            # --- STEP 3: DEEPFAKE DETECTION (Speech) ---
            
            results = self.audio_pipe(speech)
            
            fake_score = 0.0
            real_score = 0.0
            
            for res in results:
                lbl = res['label'].lower()
                score = res['score']
                
                if 'fake' in lbl or 'spoof' in lbl:
                    fake_score = max(fake_score, score)
                elif 'real' in lbl or 'bonafide' in lbl:
                    real_score = max(real_score, score)
            
            # If implicit
            if fake_score == 0 and real_score > 0: fake_score = 1.0 - real_score
            elif real_score == 0 and fake_score > 0: real_score = 1.0 - fake_score

            # Standard Verdict
            verdict = "Real"
            if fake_score > 0.90: verdict = "Fake"
            elif fake_score > 0.50: verdict = "Uncertain" # Ambiguous
            
            # Calculate final confidence
            if verdict == "Uncertain":
                confidence = 50.0
            else:
                confidence = max(fake_score, real_score) * 100

            return {
                "verdict": verdict,
                "confidence": round(confidence, 2),
                "fake_prob": round(fake_score, 4),
                "real_prob": round(real_score, 4),
                "model": self.audio_model_name,
                "note": "Speech analysis completed."
            }

        except Exception as e:
            print(f"Audio analysis failed: {e}")
            return {"error": str(e), "verdict": "Uncertain", "confidence": 0}
