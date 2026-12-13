# TrustCheck AI

TrustCheck AI helps you investigate a claim, screen an image or video for signs of AI generation, and keep the supporting evidence together in a private case.

[Run locally](RUN_COMMANDS.md) · [Vercel Hobby setup](VERCEL.md) · [UI test results](evaluation/zerogpu/TRUSTCHECK_UI.md) · [Video limitations](evaluation/video/MIXED_RESULTS.md)

## What you can do

- **Check a claim.** Enter a statement with a location and date. TrustCheck searches GNews and Tavily, uses Groq to compare the evidence, and links to the original sources. Check the dates and read the sources before sharing the answer.
- **Screen an image.** Frontier returns *Likely real*, *Likely AI*, or *Inconclusive*. Edited photos, artwork and compressed images can produce misleading results.
- **Review a YouTube link.** Gemini can summarize the first minute of a public video and suggest claims to check. Select one to open the verifier. This optional feature needs a server-side Google AI Studio key.
- **Review a video.** GPTTrace samples 16 frames. You can check a file or try a public YouTube, Instagram or X link with the local resolver enabled. Restricted posts may require a file you have permission to use.
- **Organize evidence.** Sign in or continue as a guest, create cases, save files, revisit analysis history and export PDF reports. Guest access can be lost on sign-out or when browser data is cleared.

## Reading the results

**Saving a file and screening it are separate actions.** Open the media workspace and choose **Check image** or **Check video** to run a detector. A saved file with no screening result has no verdict.

If 12 of 16 frames are flagged, the video displays **75%**. That measures how many sampled frames crossed the threshold. It does not mean there is a 75% chance the video is fake. Short edits can fall between samples. The detector cannot establish who appears in a clip, whether its audio is genuine or whether its caption is accurate.

## Tech stack

| Layer | Technology | Role |
| --- | --- | --- |
| Web app | React, TypeScript, Vite, React Router | Workspace, routing and builds |
| UI and visualization | Tailwind CSS, shadcn/ui, Radix UI, Three.js, Recharts | Forms, interactive graphics and charts |
| Data and reports | TanStack Query, jsPDF, AutoTable | Server data and PDF exports |
| API | Python 3.11, FastAPI, Uvicorn, Requests, Beautiful Soup | Session checks, evidence retrieval and serving the built app |
| Identity and storage | Supabase Auth, PostgreSQL, row-level security, Storage | Guest and account sessions, cases and private files |
| Claim verification | GNews, Tavily, Groq, Gemini | Article extraction, evidence assessment, cited answers and YouTube claim discovery |
| Hosted screening | Hugging Face Spaces, ZeroGPU, Gradio | On-demand Frontier and GPTTrace inference |
| Optional local screening | PyTorch, timm, Safetensors, ONNX Runtime Web, WebGPU, yt-dlp | Image inference, browser video checks and public link retrieval |

## Where data goes

The following describes local use. The [Vercel build](VERCEL.md) uses Tavily article text with a search excerpt fallback, direct MP4 links and authorized file attachments for social posts. It omits local inference and automatic social-video downloads.

FastAPI serves the built React app and API on one local port. The browser talks directly to Supabase for authentication and case storage. FastAPI validates the Supabase session for claims and keeps search and Groq credentials on the server.

| Mode | Processing | Requirements |
| --- | --- | --- |
| **Free ZeroGPU** | The browser sends selected media to the [screening Space](https://huggingface.co/spaces/TejaRamidi/trustcheck-screening-pilot). The service may temporarily cache uploads. | Internet access and available quota. Use non-sensitive files only. |
| **Local image** | Frontier runs in the local Python process. | Optional dependencies and verified checkpoint |
| **Local video** | The browser runs GPTTrace. The local server resolves supported public social links. | WebGPU, hardware acceleration and a 634 MB model on first use |

Matching successful cloud results are reused in memory for 30 minutes in the same tab. Optional Hugging Face sign-in is separate from TrustCheck login. If the free queue or quota is exhausted, wait or choose a configured local mode. There is no automatic paid inference fallback. Search and language-model providers have independent usage limits.

## Getting started

Use Node.js 24, npm, Python 3.11 and a configured Supabase project. Follow [RUN_COMMANDS.md](RUN_COMMANDS.md) for first-time setup, model downloads and troubleshooting. With the environment and dependencies ready, run from the repository root on macOS or Linux.

```bash
npm run build
backend/.venv/bin/python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8108
```

Open [TrustCheck locally](http://127.0.0.1:8108/upload). The standard setup supports cloud checks without downloading model weights. For local inference and social links, use the [optional setup](RUN_COMMANDS.md#optional-local-models-and-social-links).

## Repository guide

| Path | Contents |
| --- | --- |
| [src](src/) | React pages, authentication, media checks and reporting |
| [backend](backend/) | FastAPI routes, claim verifier, local inference and tests |
| [supabase/migrations](supabase/migrations/) | Database schema, ownership policies and private storage bucket |
| [evaluation](evaluation/) | Evaluation scripts, model metadata and findings. Datasets, weights and raw runs are excluded. |
| [evaluation/zerogpu](evaluation/zerogpu/) | Screening service source and UI verification notes |

## Validation and limits

The [UI test report](evaluation/zerogpu/TRUSTCHECK_UI.md) separates live service checks from simulated responses. Four of five public social links worked in that test. One Instagram reel required the upload fallback. Guest isolation tests used simulated GPU responses. These checks establish how the interface behaves, not a general accuracy rate.

See the [image model comparison](evaluation/reliability/comparison/RESULTS.md) and [mixed video evaluation](evaluation/video/MIXED_RESULTS.md) before interpreting a prediction. Model weights are distributed separately under their respective terms. The [GPTTrace browser weights](https://huggingface.co/nakas/gpttrace-video-v8) use [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
