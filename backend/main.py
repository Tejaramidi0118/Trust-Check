from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from typing import Optional, List
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import shutil
import tempfile
import os

# Import our modules
from claim_verifier import ClaimVerifier
from deepfake_detector import DeepfakeDetector

app = FastAPI(title="TrustCheck AI Backend")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

print("Initializing AI Models... (This may take a moment)")
verifier = ClaimVerifier()
detector = DeepfakeDetector()
print("AI Models Ready.")

class VerificationResponse(BaseModel):
    verdict: str
    truth_score: int
    confidence: int
    reasoning: str
    sources: List[dict]
    metadata: dict

class VisualResponse(BaseModel):
    verdict: str
    confidence: float
    fake_probability: float
    real_probability: float
    details: Optional[dict] = None

@app.get("/")
def read_root():
    return {"status": "TrustCheck AI Backend Running"}

@app.post("/verify/claim", response_model=VerificationResponse)
def verify_claim_endpoint(text: str = Form(...)): # Changed to Form for easier combining
    try:
        result = verifier.verify(text)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze/visual")
async def analyze_visual(file: UploadFile = File(...)):
    try:
        content_type = file.content_type
        print(f"Received file: {file.filename} ({content_type})")
        
        deepfake_result = {}
        
        # --- IMAGE ANALYSIS ---
        if "image" in content_type:
            contents = await file.read()
            deepfake_result = detector.analyze_image(contents)

        # --- VIDEO ANALYSIS ---
        elif "video" in content_type:
            # Save visual to temp file for OpenCV
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
                shutil.copyfileobj(file.file, tmp)
                tmp_path = tmp.name
            
            try:
                deepfake_result = detector.analyze_video(tmp_path)
            finally:
                if os.path.exists(tmp_path): 
                    try: os.remove(tmp_path)
                    except: pass

        # --- AUDIO ANALYSIS ---
        elif "audio" in content_type:
             with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                shutil.copyfileobj(file.file, tmp)
                tmp_path = tmp.name
            
             try:
                deepfake_result = detector.analyze_audio(tmp_path)
             finally:
                 if os.path.exists(tmp_path):
                     try: os.remove(tmp_path)
                     except: pass
        
        else:
            return {"error": "Unsupported file type", "verdict": "Error", "confidence": 0}
            
        # --- RETURN RESULT ---
        # Ensure we always return the expected fields
        final_verdict = deepfake_result.get("verdict", "Unknown")
        final_confidence = deepfake_result.get("confidence", 0)
        
        return {
            "verdict": final_verdict,
            "confidence": final_confidence,
            "fake_probability": deepfake_result.get("fake_prob", 0),
            "real_probability": deepfake_result.get("real_prob", 0),
            "media_analysis": deepfake_result,
            "reasoning": f"Media Analysis: {final_verdict} ({final_confidence:.1f}% confidence)"
        }

    except Exception as e:
        print(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze/image")
async def analyze_image_endpoint(file: UploadFile = File(...)):
    try:
        content_type = file.content_type
        if "image" not in content_type:
             raise HTTPException(status_code=400, detail="File must be an image")
             
        contents = await file.read()
        result = detector.analyze_image(contents)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze/video")
async def analyze_video_endpoint(file: UploadFile = File(...), context: Optional[str] = Form(None)):
    try:
        if not file.content_type.startswith('video/'):
            raise HTTPException(status_code=400, detail="Invalid file type. Please upload a video.")
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as temp_video:
            shutil.copyfileobj(file.file, temp_video)
            temp_path = temp_video.name
            
        try:
            # 1. Forensic Analysis
            media_result = detector.analyze_video(temp_path)
            
            # 2. Web Context Analysis (Hybrid)
            # Use provided context OR filename (cleaned)
            search_query = context if context else file.filename.replace('_', ' ').replace('-', ' ').split('.')[0]
            
            web_context = {"verdict": "Unchecked", "sources": []}
            # Only search if query looks meaningful (>3 chars)
            if search_query and len(search_query) > 3:
                print(f"Running Web Context Check for: {search_query}")
                try:
                    web_context = verifier.verify(search_query)
                except Exception as wc_e:
                    print(f"Web Context Check Failed: {wc_e}")

            media_result['web_context'] = web_context
            media_result['meta'] = {
                "title": file.filename,
                "description": f"Uploaded file analysis. Context: {search_query}"
            }

            return media_result
            
        finally:
            if os.path.exists(temp_path):
                try: os.remove(temp_path)
                except: pass
                
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze/audio")
async def analyze_audio_endpoint(file: UploadFile = File(...)):
    try:
        content_type = file.content_type
        if "audio" not in content_type:
             raise HTTPException(status_code=400, detail="File must be an audio file")
             
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = tmp.name
            
        try:
            result = detector.analyze_audio(tmp_path)
            if os.path.exists(tmp_path): 
                try: os.remove(tmp_path)
                except: pass
            return result
        except Exception as e:
            if os.path.exists(tmp_path): 
                try: os.remove(tmp_path)
                except: pass
            raise e
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

from media_downloader import MediaDownloader

# Initialize Downloader
downloader = MediaDownloader()

@app.post("/analyze/link")
def analyze_link_endpoint(url: str = Form(...)): # Accept URL as Form data
    try:
        print(f"Received Link Request: {url}")
        
        # 1. Download Video
        try:
            download_data = downloader.download_video(url)
            if not download_data:
                raise HTTPException(status_code=400, detail="Failed to download video from link")
            
            filepath = download_data['path']
            title = download_data['title']
            
        except Exception as e:
             raise HTTPException(status_code=400, detail=f"Download Error: {str(e)}")
             
        # 2. Analyze Media (Forensics)
        try:
            # Determine type? Assuming video for now as most links are video
            media_result = detector.analyze_video(filepath)
            
            # 3. Analyze Web Context (Fact Check on Title)
            # User wants "Search them also in web" (Reverse Search / Context)
            web_context = {"verdict": "Unchecked", "sources": []}
            if title and title != "Unknown Title":
                print(f"Running Web Context Check for: {title}")
                try:
                    web_context = verifier.verify(title)
                except Exception as wc_e:
                    print(f"Web Context Check Failed: {wc_e}")

            # 4. Merge Results
            media_result['web_context'] = web_context
            media_result['meta'] = {
                "title": title,
                "uploader": download_data.get('uploader'),
                "description": download_data.get('description')
            }
            
            # If Web Facts prove it's Real/Fake, adjust confidence? 
            # For now, just providing the data for the report.
            
            # 5. Cleanup
            downloader.cleanup(filepath)
            
            return media_result
            
        except Exception as e:
            if 'filepath' in locals(): downloader.cleanup(filepath)
            raise e

    except Exception as e:
        print(f"Link Analysis Failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
