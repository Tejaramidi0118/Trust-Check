@echo off
echo ========================================
echo Starting TrustCheck AI Frontend...
echo ========================================

echo Installing Node.js dependencies...
call npm install

echo Starting Vite Dev Server...
echo The app will be available at http://localhost:8080 or similar
npm run dev

pause
