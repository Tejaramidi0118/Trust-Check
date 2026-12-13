"""Small serverless entry point. Never mount the local media and bot routes."""
from time import monotonic

from fastapi import FastAPI, Form, HTTPException, Request

from backend.claim_access import authorize_claim
from backend.evidence_verifier import ClaimVerifier

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


class HostedVerifier(ClaimVerifier):
    """Use Tavily article text with an excerpt fallback. No direct publisher requests on Vercel."""

    def __init__(self):
        super().__init__()
        self.deadline = monotonic() + 68

    def _llm(self, system, payload, notices):
        remaining = self.deadline - monotonic()
        if remaining < 3:
            notices.append({"provider": "Groq", "status": "unavailable",
                            "message": "Time limit reached. Review the available source links."})
            return None
        self.llm_timeout = min(15, remaining)
        return super()._llm(system, payload, notices)

    def _scrape_articles(self, sources):
        articles = []
        for source in sources:
            text = source.get("snippet", "").strip()
            source["reason"] = "Search result only. No full article was retrieved."
            if len(text) >= 80 and len(articles) < 5:
                articles.append({**source, "basis": "Search excerpt", "content": text[:3000]})
        return articles


@app.get("/api/claim")
def health():
    return {"status": "ok", "evidence": "Tavily articles and excerpts"}


@app.post("/api/claim")
def check(request: Request, text: str = Form(..., max_length=2000)):
    if not text.strip():
        raise HTTPException(422, "Enter a claim.")
    authorize_claim(request)
    try:
        result = HostedVerifier().verify(text)
    except Exception:
        raise HTTPException(502, "Evidence verification is temporarily unavailable.") from None
    if result.get("sources"):
        result["providers"].append({
            "provider": "Evidence", "status": "ok",
            "message": "Tavily article text is preferred. Search excerpts may omit context. Open the sources to review coverage.",
        })
    return result
