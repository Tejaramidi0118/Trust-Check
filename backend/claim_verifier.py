import spacy
from duckduckgo_search import DDGS
from typing import List, Dict, Any
import re
from datetime import datetime

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Downloading spaCy model...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "spacy", "download", "en_core_web_sm"])
    nlp = spacy.load("en_core_web_sm")

class ClaimVerifier:
    def __init__(self):
        self.ddgs = DDGS()
        # Robust trust map
        self.trust_score_map = {
            "reuters.com": 30, "apnews.com": 30, "bbc.com": 25, "cnn.com": 20,
            "nytimes.com": 25, "washingtonpost.com": 25, "theguardian.com": 25,
            "aljazeera.com": 20, "gov": 40, "europa.eu": 40, "un.org": 40,
            "who.int": 40, "snopes.com": -100, "politifact.com": -100,
            "factcheck.org": -100, "altnews.in": -100, "boomlive.in": -100
        }

    def verify(self, claim: str) -> Dict[str, Any]:
        """
        Verify a claim using Web Search and Truth Scoring.
        """
        print(f"Verifying Claim: {claim}")
        
        # 1. Search
        # We search for the claim directly and a "fact check" version
        queries = [claim, f"{claim} fact check", f"{claim} true or false"]
        sources = []
        seen_urls = set()
        
        try:
            # Fetch up to 10 results total
            for q in queries[:2]:
                results = self.ddgs.text(q, max_results=5)
                if results:
                    for res in results:
                        if res['href'] not in seen_urls:
                            sources.append({
                                "title": res['title'],
                                "url": res['href'],
                                "snippet": res['body'],
                                "source": self._extract_domain(res['href']),
                                "timestamp": datetime.now().isoformat()
                            })
                            seen_urls.add(res['href'])
        except Exception as e:
            print(f"Search failed: {e}")
            return {"error": "Search failed", "verdict": "Error", "truth_score": 0}

        # 2. Score
        score = 0
        high_trust_count = 0
        fact_check_debunk = False
        
        relevant_sources = []
        
        claim_doc = nlp(claim.lower())
        claim_keywords = [t.text for t in claim_doc if not t.is_stop and not t.is_punct]
        
        for s in sources:
            content = (s['title'] + " " + s['snippet']).lower()
            
            # Relevance Check (at least 30% keywords match)
            if not claim_keywords:
                match_ratio = 1.0 # fallback
            else:
                matches = sum(1 for k in claim_keywords if k in content)
                match_ratio = matches / len(claim_keywords)
            
            if match_ratio < 0.3: continue # Skip irrelevant
            
            relevant_sources.append(s)
            
            # Trust Scoring
            domain_points = 5 # Base points for "found on web"
            for domain, points in self.trust_score_map.items():
                if domain in s['source']:
                    if points < 0: # Fact Check Site
                        # Check if they say it's false
                        if "false" in content or "fake" in content or "debunk" in content:
                            fact_check_debunk = True
                            domain_points = -50
                        else:
                            domain_points = 10 # They mentioned it but didn't say "False" in snippet
                    else:
                        domain_points = points
                        if points >= 20: high_trust_count += 1
                    break
            
            score += domain_points

        # 3. Final Verdict logic based on user prompt
        # "+30 if 2+ high-trust sources"
        if high_trust_count >= 2: score += 30
        
        # Cap score
        score = max(0, min(100, score))
        
        if fact_check_debunk: 
            score = 0
            verdict = "False Claim"
        elif score >= 70:
            verdict = "Likely True"
        elif score >= 40:
            verdict = "Possibly True"
        else:
            verdict = "Unverified"
            
        return {
            "verdict": verdict,
            "truth_score": score,
            "confidence": score, # Roughly same for now
            "reasoning": f"Found {len(relevant_sources)} relevant sources. {high_trust_count} high-trust." + (" Fact-checkers debunked this." if fact_check_debunk else ""),
            "sources": relevant_sources[:5],
            "metadata": {"query": claim}
        }

    def _extract_domain(self, url: str) -> str:
        try:
            return url.split('/')[2]
        except:
            return "unknown"
