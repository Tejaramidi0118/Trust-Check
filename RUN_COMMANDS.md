# Run TrustCheck AI locally

Run these commands in Bash or Zsh from the folder containing `package.json` and `backend/`. Use Node.js 24 with npm and Python 3.11. The standard setup serves the built UI and API together at [127.0.0.1:8108](http://127.0.0.1:8108/upload).

## First-time setup

### 1. Configure Supabase

Use the existing configured project if you have one. For a **new, empty** Supabase project, run the two SQL files in [supabase/migrations](supabase/migrations/) in ascending filename order in the SQL editor. They create the tables, access policies and private `media-files` bucket. Skip the older standalone `supabase_setup.sql`. Enable anonymous sign-ins in Supabase Auth if you want **Continue as guest**.

### 2. Create the environment files

These commands preserve existing settings.

```bash
test -f .env || cp .env.example .env
test -f backend/.env || cp backend/.env.example backend/.env
```

| File | Setting | Value to supply |
| --- | --- | --- |
| `.env` | `VITE_SUPABASE_URL` | Supabase project URL |
| `.env` | `VITE_SUPABASE_PUBLISHABLE_KEY` | Public browser key for that project |
| `backend/.env` | `GNEWS_API_KEY`, `TAVILY_API_KEY` | Server-side search credentials for claim checks |
| `backend/.env` | `GEMINI_API_KEY` | Optional YouTube review. Use a free Google AI Studio project with billing disabled. |
| `backend/.env` | `GROQ_API_KEY`, `GROQ_MODEL` | Groq credential and model for evidence assessment. The default is `openai/gpt-oss-20b`. |
| `backend/.env` | `MEDIA_SCREENING_ENABLED` | Keep `false`. This controls the legacy detector. |
| `backend/.env` | `HF_TOKEN` | Leave empty for web app use. Optional Hugging Face sign-in runs in the browser. |

All `VITE_` settings become public in the browser bundle. Keep secret keys out of that file. Rebuild after changing browser settings and restart the server after changing backend settings.

### 3. Install and build

```bash
npm ci
npm run build
python3.11 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements-demo.txt
```

## Start or restart

With dependencies installed and the frontend built, run just this command.

```bash
backend/.venv/bin/python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8108
```

Open [Media evidence](http://127.0.0.1:8108/upload) or [Claim verifier](http://127.0.0.1:8108/verify-claim). Sign in or continue as a guest. Select **Free ZeroGPU** and choose a non-sensitive image or a 1–60 second MP4 up to 50 MB. Click **Check image** or **Check video**. To use your own free quota, choose **Connect free Hugging Face account**. The registered callback is `http://127.0.0.1:8108/auth/hf`. Use the exact host and port.

Stop with **Ctrl+C**. After UI edits, run `npm run build` again. If the port is busy, check the existing server before starting another one.

```bash
curl -fsS http://127.0.0.1:8108/health
lsof -nP -iTCP:8108 -sTCP:LISTEN
```

The health endpoint checks the process only. Verify authentication, provider access and predictions through the UI.

## Optional local models and social links

Keep local endpoints on loopback. The Frontier endpoint has no login check. This setup uses a separate environment so the smaller demo installation remains available.

```bash
python3.11 -m venv backend/.venv-local
backend/.venv-local/bin/python -m pip install -r backend/requirements-frontier.txt
mkdir -p evaluation/readiness/model-cache evaluation/video/cache
```

Skip downloads if the matching files are already present. For local images, download [Frontier](https://huggingface.co/Thermostatic/community-forensics-frontier-detector-2026-08).

```bash
curl -fL 'https://huggingface.co/Thermostatic/community-forensics-frontier-detector-2026-08/resolve/16db135220b318d811b207db576d90368980b595/model.safetensors' \
  -o evaluation/readiness/model-cache/trial-model.safetensors
```

For browser video inference, download [GPTTrace v8](https://huggingface.co/nakas/gpttrace-video-v8). Keep `node_modules` installed for ONNX Runtime assets. The server checks model hashes before use.

```bash
curl -fL 'https://huggingface.co/nakas/gpttrace-video-v8/resolve/871aa986c6df888d35b6e7747d3d6b5eeac65226/onnx/frames_fp16w.onnx' \
  -o evaluation/video/cache/frames.onnx
```

Stop the standard server first. Start the local version with both features enabled.

```bash
FRONTIER_LOCAL=1 TRUSTCHECK_VIDEO_LOCAL=1 backend/.venv-local/bin/python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8108
```

Select **Local** in the media workspace. For video, use a WebGPU-capable browser with hardware acceleration. Try **Video file** or **Paste link**. Public YouTube, Instagram and X links depend on yt-dlp and platform availability. The resolver uses no personal cookies. If a post is inaccessible, upload an authorized file. Direct HTTPS video URLs need a browser-readable response without redirects.

## Development and checks

For hot reload, run the following in two separate terminals from the project root. Vite proxies claim and analysis requests to port 8000. Use the combined server on 8108 for OAuth and local video assets.

```bash
backend/.venv/bin/python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

```bash
npm run dev -- --host 127.0.0.1
```

For a local build, type check and API smoke tests with mocked provider calls, run the following.

```bash
npm run build
npx tsc --noEmit -p tsconfig.app.json
backend/.venv/bin/python -m pip install httpx
(cd backend && .venv/bin/python -m unittest discover -s tests -p 'test_demo.py')
```

The wider research suite needs additional media dependencies and test assets. See the [UI verification report](evaluation/zerogpu/TRUSTCHECK_UI.md) for live and simulated checks. Claim checks are limited to three per user per minute and 30 total per hour in each server process. If a provider quota is exhausted, wait for it to reset.

## Article coverage and YouTube claims

In **Claim verifier**, run a specific statement and inspect the coverage label for each assessed source. Tavily requests article text in a basic search. The coverage label shows whether the verifier used selected passages or all returned text. Extracted text may omit parts of the original page. If the provider omits text, local checks can still try the publisher directly. Hosted checks fall back to excerpts.

Under **Video & link verification**, select **Paste link** and paste a public YouTube URL. **Review YouTube video** asks Gemini for the first minute, then offers up to three suggested claims. Select **Check this claim** to edit the statement before submitting it. A missing key or exhausted quota leaves GPTTrace available for MP4 checks. The video summary cannot establish authenticity. Use public, non-sensitive links only.
