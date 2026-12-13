from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request, Response
from pydantic import BaseModel
from typing import Optional, List
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import shutil
import tempfile
import os

# Import our modules
from evidence_verifier import ClaimVerifier
from functools import lru_cache
from screening import screening_result
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from claim_access import authorize_claim
import frontier
import video_preview
import youtube_review

app = FastAPI(title="TrustCheck AI Backend")

app.include_router(frontier.router)
app.include_router(video_preview.router)
app.include_router(youtube_review.router)

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://127.0.0.1:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

verifier = ClaimVerifier()

def media_enabled():
    return os.getenv("MEDIA_SCREENING_ENABLED", "false").lower() == "true"

@lru_cache(maxsize=1)
def get_detector():
    if not media_enabled():
        raise HTTPException(status_code=503, detail="Media screening is unavailable while detectors are being evaluated. Your file is not classified as real or fake.")
    try:
        from deepfake_detector import DeepfakeDetector
        return DeepfakeDetector()
    except Exception:
        raise HTTPException(status_code=503, detail="The media detector could not load. No authenticity conclusion was made.")

@app.get("/capabilities")
def capabilities():
    return {"frontier": frontier.enabled(), "media_screening": "experimental" if media_enabled() else "unavailable", "message": "Experimental media screening is configured." if media_enabled() else "Saving a case does not run a check. Use the experimental checks above for images, videos and links."}

DIST = Path(__file__).resolve().parents[1] / "dist"

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/verify/claim")
def verify_claim_endpoint(request: Request, text: str = Form(..., max_length=2000)):
    if not text.strip():
        raise HTTPException(422, "Enter a claim.")
    authorize_claim(request)
    try:
        result = verifier.verify(text)
        return result
    except Exception as e:
        if isinstance(e, ValueError):
            raise HTTPException(status_code=422, detail=str(e))
        raise HTTPException(status_code=502, detail="Evidence verification is temporarily unavailable.")

@app.post("/analyze/visual")
async def analyze_visual(file: UploadFile = File(...)):
    content_type = file.content_type or ""
    media_type = content_type.split("/")[0]
    if media_type not in {"image", "video", "audio"}:
        raise HTTPException(status_code=415, detail="Choose an image, video, or audio file.")
    detector = get_detector()
    contents = await file.read(50 * 1024 * 1024 + 1)
    if not contents or len(contents) > 50 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Choose a nonempty file up to 50 MB.")
    try:
        if media_type == "image":
            result = detector.analyze_image(contents)
        else:
            suffix = os.path.splitext(file.filename or "")[1] or (".mp4" if media_type == "video" else ".wav")
            with tempfile.NamedTemporaryFile(suffix=suffix) as tmp:
                tmp.write(contents)
                tmp.flush()
                result = detector.analyze_video(tmp.name) if media_type == "video" else detector.analyze_audio(tmp.name)
        return screening_result(result, media_type)
    except Exception:
        raise HTTPException(status_code=503, detail="The detector could not complete this check. No authenticity conclusion was made.")

@app.post("/analyze/image")
async def analyze_image_endpoint(file: UploadFile = File(...)):
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(status_code=415, detail="Choose an image.")
    return await analyze_visual(file)

@app.post("/analyze/video")
async def analyze_video_endpoint(file: UploadFile = File(...), context: Optional[str] = Form(None)):
    if not (file.content_type or "").startswith("video/"):
        raise HTTPException(status_code=415, detail="Choose a video.")
    return await analyze_visual(file)

@app.post("/analyze/audio")
async def analyze_audio_endpoint(file: UploadFile = File(...)):
    if not (file.content_type or "").startswith("audio/"):
        raise HTTPException(status_code=415, detail="Choose an audio file.")
    return await analyze_visual(file)

@app.post("/analyze/link")
def analyze_link_endpoint(url: str = Form(...)): # Accept URL as Form data
    get_detector()
    from media_downloader import MediaDownloader
    downloader = MediaDownloader()
    try:
        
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
            media_result = get_detector().analyze_video(filepath)
            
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
            
            return screening_result(media_result, "video")
            
        except Exception as e:
            if 'filepath' in locals(): downloader.cleanup(filepath)
            raise e

    except Exception as e:
        print(f"Link Analysis Failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/bot/whatsapp")
async def whatsapp_webhook(request: Request):
    """
    Endpoint that Twilio calls when a user sends a message to the WhatsApp bot.
    """
    get_detector()
    from whatsapp_handler import process_whatsapp_message
    try:
        # Parse Form Data from Twilio
        form_data = await request.form()
        data = {k: v for k, v in form_data.items()}
        
        print(f"Incoming WhatsApp Message from: {data.get('From', 'Unknown')}")
        
        # Initialize media models only for media requests.
        twiml_response = await process_whatsapp_message(data, get_detector())
        
        return Response(content=twiml_response, media_type="application/xml")
        
    except Exception as e:
        print(f"WhatsApp Webhook Error: {e}")
        # Return generic error TwiML
        from twilio.twiml.messaging_response import MessagingResponse
        resp = MessagingResponse()
        resp.message("⚠️ System Error. Please try again later.")
        return Response(content=str(resp), media_type="application/xml")

if (DIST / "index.html").is_file():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path in {"fevicon.ico", "robots.txt"}:
            return FileResponse(DIST / path)
        if path.split("/")[0] not in {"", "auth", "dashboard", "cases", "upload", "analysis",
                                     "reports", "settings", "verify-claim"}:
            raise HTTPException(404)
        return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})
else:
    app.get("/")(health)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
