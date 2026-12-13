# TrustCheck AI on Vercel Hobby

The personal, non-commercial demo runs at [TrustCheck AI](https://trustcheckai-web.vercel.app). Use one Vite project at the repository root. The browser serves the React UI from static assets, uses Supabase directly and sends explicit media checks to the existing Hugging Face Space. Claims and optional YouTube reviews use Vercel Python functions in Mumbai (`bom1`).

## Release checks

- Revoke the historical GNews and Serper credentials and replace the Tavily key previously shared outside the app. Do not reuse exposed values. The hosted verifier needs no Serper key.
- Use free plans without paid overages. Check each provider's dashboard. The application's in-memory limits reset on restart and apply separately to each warm function instance. They cannot guarantee a global cost cap.
- Confirm the private storage bucket, row-level policies and guest access on Supabase. Restore email verification for public account registration before launch.
- Use a **Hobby** personal account and leave automatic paid upgrades and paid add-ons disabled. Connecting the repository or importing a project may trigger a deployment. Wait for approval.

## Production configuration

Use Node.js 24 and the repository root. The checked-in [vercel.json](vercel.json) selects Vite, runs `npm ci` and `npm run build:vercel`, publishes `dist` and routes SPA navigations to the UI. Keep the Python functions at `/api/claim` and `/api/youtube`. Root [requirements.txt](requirements.txt) loads the lightweight demo dependencies.

| Environment variable | Purpose |
| --- | --- |
| VITE_SUPABASE_URL | Public Supabase project URL |
| VITE_SUPABASE_PUBLISHABLE_KEY | Public publishable key for that project |
| GNEWS_API_KEY | Server-only news search key |
| TAVILY_API_KEY | Server-only web search key |
| GEMINI_API_KEY | Optional Google AI Studio credential from a project with billing disabled. Leave blank to skip YouTube review. |
| GROQ_API_KEY | Server-only evidence assessment key |
| GROQ_MODEL | Optional Groq model override |
| VITE_HF_ORIGIN | Exact HTTPS production origin, no trailing slash |
| VITE_HF_CLIENT_ID | Public client ID for the registered production callback |

Set private variables as sensitive server settings in Production only. Do not copy local environment files into Git or set a Hugging Face token, OAuth secret, Supabase service role key, or local media flags. Changing VITE_ settings requires a fresh build.

### Hugging Face sign-in

For a new production domain, register a **public** Hugging Face OAuth application with PKCE, scopes `openid profile`, and the exact callback `https://trustcheckai-web.vercel.app/auth/hf`. Keep the existing localhost registration separate. Set the two public HF values above for that origin. Preview domains and builds without both settings hide sign-in. Anonymous checks remain subject to available quota. Connected checks require the free personal profile check. Disconnecting or refreshing clears the in-memory account session.

Add the actual production origin and required authentication redirects in Supabase Auth too. The HF callback belongs to Hugging Face, separate from Supabase.

## What changes online

- Direct HTTPS MP4 links must allow cross-origin browser reads without redirects. The browser sends the video directly to the screening Space upon request. Use non-sensitive media up to 50 MB, 1–60 seconds and at least 16 frames.
- When the server reports a configured Gemini key, **Review YouTube video** sends a public video ID to Gemini 3.1 Flash-Lite, requesting the first 60 seconds. Users may open one proposed claim in the verifier and edit it before searching. There is no automatic follow-up spend. Gemini does not classify frames.
- For GPTTrace, YouTube, Instagram and X post URLs display a sanitized link to the original and ask for an authorized MP4 copy. A result describes only that file. It does not verify that the file matches the post. Automatic platform retrieval remains exclusive to the [local setup](RUN_COMMANDS.md#optional-local-models-and-social-links).
- Hosted claims request extracted article text in the same Tavily basic search. GNews and Tavily snippets are fallbacks. The function never fetches publisher pages directly. The verifier ranks passages across available article text and sends up to five sources in one structured assessment. It limits passage text to 3,600 UTF-8 bytes total and caps the search, assessment and answer responses separately. The UI distinguishes selected passages from all returned text. Each source gets at most one vote. Quoted evidence must appear in the selected passages. If final answer generation fails, the summary retains links to validated evidence.
- No local inference, public media proxy, model weights or bot routes are exposed by the hosted function.

## Local checks without publishing

Use the existing [development environment](RUN_COMMANDS.md). The following writes the hosted bundle outside the normal local dist folder.

```bash
npm run build:vercel -- --outDir /tmp/trustcheck-hobby
npx tsc --noEmit -p tsconfig.app.json
backend/.venv/bin/python -m unittest discover -s tests
```

For a simulated HTTPS browser test, use Chrome, playwright-core available to Node, and an authorized local MP4 fixture. The only remote reads below download the Space's public API metadata. The test blocks other network traffic and uses FastAPI TestClient, simulated auth, Gemini and Groq results, media responses and claim errors. Install httpx in the backend test environment. Set TEST_LIVE_TAVILY=1 only to opt into a single real basic search with free credits available.

```bash
VITE_HF_ORIGIN=https://trustcheck.test VITE_HF_CLIENT_ID=test-public-client \
VITE_SUPABASE_URL=https://fixture.supabase.co VITE_SUPABASE_PUBLISHABLE_KEY=fixture \
npm run build:vercel -- --outDir /tmp/trustcheck-hobby-test
curl -fsSL https://tejaramidi-trustcheck-screening-pilot.hf.space/config -o /tmp/tc-hf-config.json
curl -fsSL https://tejaramidi-trustcheck-screening-pilot.hf.space/gradio_api/info -o /tmp/tc-hf-info.json
TEST_DIST=/tmp/trustcheck-hobby-test TEST_META=/tmp/tc-hf- TEST_MP4=/path/to/sample.mp4 \
node evaluation/zerogpu/vercel-ui.cjs
```

## Checks after a separately approved deployment

Verify GET /api/claim, a guest claim with citations, direct navigation to /upload, the actual OAuth redirect and disconnect, a permitted cross-origin MP4 and a social attachment. Check usage in each dashboard. A local build cannot validate the production domain, provider availability, platform routing or latency.

[Hobby plan](https://vercel.com/docs/plans/hobby) · [Acceptable use](https://vercel.com/legal/acceptable-use-policy) · [Python functions](https://vercel.com/docs/functions/runtimes/python) · [Hugging Face OAuth](https://huggingface.co/docs/hub/en/oauth)


## Verification record, 13 December 2026

- The local Vercel build returned two same-day sources for the dated Kohli claim and excluded three stale or undated results. The historical World Cup control returned contradictory evidence. Publication dates alone cannot establish when an event happened.
- Tested MP4 preview, eight-frame manual inspection, social-post attachments and mobile layout at 375 px. Manual inspection runs in the browser without a model score.
- Local inference through the UI flagged 0/16 frames for realvideo.mp4 and 16/16 for fakeasteriod.mp4. Frontier flagged both lion images, including a false positive, and returned inconclusive for the other two files. These samples cannot establish accuracy.
- The shared GPU quota was exhausted. A personal free login on localhost succeeded and the hosted detector flagged 0/16 frames on the MDN flower sample. On the rebuilt local UI the live Space flagged 16/16 frames on fakeasteriod.mp4 and returned Likely AI for lionai.jpg. Manual review displayed all eight frames during inference.
- Live Gemini UI checks passed on Me at the zoo, Big Buck Bunny and a neural network explainer. Verified claim handoff. After refining the prompt, the cartoon produced no factual claims and the zoo clip yielded an elephant claim. Verify the production OAuth callback after a new build. Keep API keys server-side.
