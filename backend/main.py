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
                if os.path.exists(tmp_path): os.remove(tmp_path)

        # --- AUDIO ANALYSIS ---
        elif "audio" in content_type:
             with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                shutil.copyfileobj(file.file, tmp)
                tmp_path = tmp.name
            
             try:
                deepfake_result = detector.analyze_audio(tmp_path)
             finally:
                 if os.path.exists(tmp_path): os.remove(tmp_path)
        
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

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
