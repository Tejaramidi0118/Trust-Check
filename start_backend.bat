@echo off
echo ========================================
echo Setting up TrustCheck AI Backend...
echo ========================================

echo Installing Python dependencies...
pip install -r backend/requirements.txt

echo Downloading spaCy model...
python -m spacy download en_core_web_sm

echo Starting FastAPI Backend Server...
echo The server will run at http://localhost:8000
python backend/main.py

pause
