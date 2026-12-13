import os
import spacy
from duckduckgo_search import DDGS
from typing import List, Dict, Any
import re
from datetime import datetime, timedelta
import concurrent.futures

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
        # Initialize NLI Model for AI Verification
        try:
            from sentence_transformers import CrossEncoder
            # DeBERTa v3 small is fast and highly accurate for NLI
            print("Loading AI Fact-Checking Model (DeBERTa-v3)...")
            self.nli_model = CrossEncoder('cross-encoder/nli-deberta-v3-small')
        except Exception as e:
            print(f"Warning: Could not load NLI model: {e}")
            self.nli_model = None

        # Robust trust map (Expanded as per user request for "Google-like" coverage)
        self.trust_score_map = {
            # TIer 1: Wire Agencies & Global Majors (+30)
            "reuters.com": 30, "apnews.com": 30, "afp.com": 30, "bloomberg.com": 30,
            "bbc.com": 30, "bbc.co.uk": 30, "npr.org": 30, "pbs.org": 30,
            
            # Tier 2: Reputable News (+25)
            "nytimes.com": 25, "washingtonpost.com": 25, "theguardian.com": 25,
            "wsj.com": 25, "ft.com": 25, "economist.com": 25, "usatoday.com": 20,
            "cnn.com": 20, "nbcnews.com": 20, "cbsnews.com": 20, "abcnews.go.com": 20,
            "aljazeera.com": 20, "dw.com": 20, "france24.com": 20, "smh.com.au": 20,
            "thehindu.com": 20, "indianexpress.com": 20, "ndtv.com": 20, "hindustantimes.com": 20,
            
            # Tier 3: Official/Gov (+40)
            "gov": 40, "europa.eu": 40, "un.org": 40, "who.int": 40, "nasa.gov": 40,
            "pib.gov.in": 50, "india.gov.in": 40, "whitehouse.gov": 40,
            
            # Tier 4: Fact Checkers - Heavily Weighted
            "snopes.com": 100, "politifact.com": 100, "factcheck.org": 100,
            "altnews.in": 100, "boomlive.in": 100, "thelogicalindian.com": 100,
            "fullfact.org": 100, "vishvasnews.com": 100,
            
            # Tier 5: Social/Other
            "twitter.com": 5, "x.com": 5, "facebook.com": 2, "instagram.com": 2,
            "youtube.com": 5, "t.me": 0, "reddit.com": 2
        }

    def verify(self, claim: str) -> Dict[str, Any]:
        """
        Verify a claim using the 5-Phase Media Claim Verifier logic.
        """
        print(f"Verifying Claim: {claim}")
        
        # --- PHASE 1: BREAKDOWN (Extraction) ---
        extraction = self._extract_claim_elements(claim)
        
        # --- PHASE 2: PARALLEL SEARCH ---
        queries = self._generate_queries(claim, extraction)
        sources = self._search_web_parallel(queries)
        
        # --- PHASE 3: AI TRUTH SCORING (NLI) ---
        score_data = self._calculate_truth_score(claim, sources)
        
        # --- PHASE 4: VERDICT GENERATION ---
        verdict_data = self._generate_verdict(score_data['score'], score_data['high_trust_count'], score_data['debunked'])
        
        return {
            "verdict": verdict_data['verdict'],
            "confidence": verdict_data['confidence'],
            "truth_score": score_data['score'],
            "reasoning": self._generate_reasoning(score_data, verdict_data, extraction),
            "sources": score_data['relevant_sources'],
            "metadata": {
                "query": claim,
                "extraction": extraction,
                "ai_analysis": score_data.get('ai_logs', [])
            }
        }

    def _extract_claim_elements(self, claim: str) -> Dict[str, str]:
        doc = nlp(claim)
        
        elements = {"EVENT": [], "GPE": [], "DATE": [], "ORG": []}
        
        for ent in doc.ents:
            if ent.label_ in elements:
                elements[ent.label_].append(ent.text)
                
        return {
            "event": " ".join(elements["EVENT"]) if elements["EVENT"] else "general event",
            "location": " ".join(elements["GPE"]) if elements["GPE"] else None,
            "date": " ".join(elements["DATE"]) if elements["DATE"] else None,
            "org": " ".join(elements["ORG"]) if elements["ORG"] else None
        }

    def _generate_queries(self, claim: str, extraction: Dict[str, str]) -> List[str]:
        queries = [claim]
        
        # Specific queries based on extracted entities
        if extraction['location'] and extraction['date']:
            queries.append(f"{extraction['event']} in {extraction['location']} {extraction['date']}")
        
        queries.append(f"{claim} fact check")
        queries.append(f"is it true that {claim}")
        
        # Twitter style
        queries.append(f"{claim} site:twitter.com")
        
        return queries[:4] # Limit queries

    def _search_web_parallel(self, queries: List[str]) -> List[Dict]:
        import requests
        import json
        all_sources = []
        seen_urls = set()
        
        # --- SOURCE 1: GNews.io (Breaking News) ---
        try:
            gnews_key = os.environ["GNEWS_API_KEY"]
            gnews_url = f"https://gnews.io/api/v4/search?q={queries[0]}&lang=en&max=5&apikey={gnews_key}"
            response = requests.get(gnews_url)
            
            if response.status_code == 200:
                data = response.json()
                if 'articles' in data:
                    for article in data['articles']:
                        if article['url'] not in seen_urls:
                            all_sources.append({
                                "type": "news",
                                "title": article['title'],
                                "url": article['url'],
                                "snippet": article['description'],
                                "source_domain": article['source']['name'],
                                "timestamp": article['publishedAt']
                            })
                            seen_urls.add(article['url'])
        except Exception:
            print("GNews unavailable.")

        # --- SOURCE 2: GOOGLE SEARCH (Serper.dev) ---
        serper_api_key = os.getenv("SERPER_API_KEY")
        if not serper_api_key:
            return all_sources
        try:
            print(f"Searching Google (Serper) for: {queries[0]}")
            url = "https://google.serper.dev/search"
            # Request knowledge graph and answer box explicitly
            payload = json.dumps({
                "q": queries[0],
                "num": 7
            })
            headers = {
                'X-API-KEY': serper_api_key,
                'Content-Type': 'application/json'
            }
            
            response = requests.request("POST", url, headers=headers, data=payload)
            if response.status_code == 200:
                data = response.json()
                
                # 1. Capture Direct Answer (Google Knowledge)
                # This fixes "facts showing wrong" - uses Google's direct knowledge
                if 'knowledgeGraph' in data:
                    kg = data['knowledgeGraph']
                    all_sources.append({
                        "type": "fact_card", # High authority
                        "title": kg.get('title', 'Google Knowledge Graph'),
                        "url": kg.get('website', 'google.com'),
                        "snippet": f"Fact: {kg.get('description', '')} {kg.get('type', '')} {kg.get('attributes', '')}",
                        "source_domain": "Google Knowledge Graph",
                        "timestamp": datetime.now().isoformat()
                    })
                    
                if 'answerBox' in data:
                     ab = data['answerBox']
                     all_sources.append({
                        "type": "fact_card",
                        "title": ab.get('title', 'Direct Answer'),
                        "url": "google.com",
                        "snippet": f"Answer: {ab.get('answer', '')} {ab.get('snippet', '')}",
                        "source_domain": "Google Direct Answer",
                        "timestamp": datetime.now().isoformat()
                    })

                # 2. Capture Organic Results
                if 'organic' in data:
                    for res in data['organic']:
                        if res['link'] not in seen_urls:
                            all_sources.append({
                                "type": "web",
                                "title": res['title'],
                                "url": res['link'],
                                "snippet": res.get('snippet', ''),
                                "source_domain": self._extract_domain(res['link']),
                                "timestamp": res.get('date', datetime.now().isoformat())
                            })
                            seen_urls.add(res['link'])
            else:
                 print(f"Serper API Error: {response.status_code}")

        except Exception as e:
            print("Serper search unavailable.")

        # --- SOURCE 3: GOOGLE FACT CHECK SIMULATION (Targeted Serper) ---
        # Simulates the Google Fact Check Tools API by querying top fact-check sites directly
        try:
            fc_query = f"{queries[0]} site:politifact.com OR site:snopes.com OR site:factcheck.org OR site:altnews.in OR site:boomlive.in"
            print(f"Searching Fact Checks: {fc_query}")
            
            payload = json.dumps({
                "q": fc_query,
                "num": 3
            })
            headers = {
                'X-API-KEY': serper_api_key,
                'Content-Type': 'application/json'
            }
            
            response = requests.request("POST", url, headers=headers, data=payload)
            if response.status_code == 200:
                data = response.json()
                if 'organic' in data:
                    for res in data['organic']:
                        if res['link'] not in seen_urls:
                            all_sources.append({
                                "type": "fact_check", # Special type 
                                "title": res['title'],
                                "url": res['link'],
                                "snippet": res.get('snippet', ''),
                                "source_domain": self._extract_domain(res['link']),
                                "timestamp": res.get('date', datetime.now().isoformat())
                            })
                            seen_urls.add(res['link'])
        except Exception as e:
            print("Fact check unavailable.")

        return all_sources

    def _calculate_truth_score(self, claim: str, sources: List[Dict]) -> Dict:
        score = 0
        total_weight = 0
        high_trust_count = 0 
        debunked = False
        relevant_sources = []
        ai_logs = []
        
        # Pre-filter sources
        claim_keywords = set(claim.lower().split()) - {'this', 'is', 'a', 'the', 'in', 'on', 'at', 'of'}
        
        # Collect candidates
        candidates = []
        
        # --- PHASE 3A: DEEP SCRAPING (Top 3 Sources) ---
        # User requested: "check the information inside the sources"
        import requests
        from bs4 import BeautifulSoup
        
        print("DEBUG: Deep Scraping Top Sources...")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        for i, s in enumerate(sources):
            # Only scrape top 3 for speed, unless we need more
            if i < 3 and s.get('type') != 'fact_card':
                try:
                    # Simple scrape with timeout
                    # Verify we aren't downloading binary files
                    head = requests.head(s['url'], timeout=2, headers=headers)
                    if 'text/html' in head.headers.get('Content-Type', ''):
                        page = requests.get(s['url'], timeout=3, headers=headers)
                        if page.status_code == 200:
                            soup = BeautifulSoup(page.content, 'html.parser')
                            # Get main text (paragraphs)
                            paras = soup.find_all('p')
                            full_text = " ".join([p.text for p in paras[:8]]) # Increased to 8 paras
                            
                            if len(full_text) > 100:
                                 # print(f"DEBUG: Scraped {len(full_text)} chars from {s['source_domain']}")
                                 s['deep_content'] = full_text
                except:
                    pass
            
            # Use Scraped content if available, else Snippet
            content = s.get('deep_content', s['snippet'])
            # Ensure we don't exceed model limits (truncate to ~500 chars for speed/context)
            content = (s['title'] + ". " + content)[:1200] 
            
            # Keyword check
            match_count = sum(1 for k in claim_keywords if k in content.lower())
            if match_count >= 1: 
               candidates.append((s, content))

        # --- PHASE 3B: AI INFERENCE ---
        if self.nli_model and candidates:
            # Prepare pairs: (Evidence, Claim)
            pairs = [(cand[1], claim) for cand in candidates]
            try:
                scores = self.nli_model.predict(pairs)
                
                # Apply Softmax
                import numpy as np
                def softmax(x):
                    e_x = np.exp(x - np.max(x))
                    return e_x / e_x.sum()
                
                probs = [softmax(s) for s in scores]
                
                for i, (prob, (s, content)) in enumerate(zip(probs, candidates)):
                    p_contra = prob[0]
                    p_entail = prob[1]
                    p_neutral = prob[2]
                    
                    verdict_lbl = "Neutral"
                    if p_entail > 0.5: verdict_lbl = "Entailment"
                    elif p_contra > 0.5: verdict_lbl = "Contradiction"
                    
                    ai_log = f"Source: {s['source_domain']} | Verdict: {verdict_lbl} (E:{p_entail:.2f}, C:{p_contra:.2f})"
                    print(f"AI Check: {ai_log}")
                    ai_logs.append(ai_log)
                    
                    # --- SCORING LOGIC ---
                    domain = s['source_domain'].lower()
                    weight = 1.0 # Default weight for unknown sources (e.g. hackathon sites)
                    found_trust = False
                    
                    for trusted, w in self.trust_score_map.items():
                        if trusted in domain or trusted in s['url']:
                            weight = w / 10.0
                            if w == 100: weight = 4.0 
                            found_trust = True
                            break
                    
                    # Logic Correction:
                    # If AI is super confident (>0.9), it means the text literally says "Claim is True".
                    # Even if the source is unknown, we should trust the semantic match significantly.
                    
                    if p_entail > 0.6: # Relaxed threshold
                        base_score = 25 * weight
                        
                        # BOOST: If Entailment is very high (>0.85), give bonus points
                        # This bridges the gap for "Unknown but Official" sites
                        if p_entail > 0.85:
                             base_score += 20 # Bonus for exact semantic match
                        
                        score += base_score * p_entail
                        relevant_sources.append(s)
                        if weight >= 2.0: high_trust_count += 1
                        
                    elif p_contra > 0.6:
                        score -= 35 * weight * p_contra # Penalty
                        relevant_sources.append(s)
                        # REMOVED: debunked = True (Too aggressive)
                        # Instead, let the negative score speak for itself.
                    
                    elif p_neutral > 0.6:
                        # Fallback for Neutral
                        match_count = sum(1 for k in claim_keywords if k in content.lower())
                        if match_count >= len(claim_keywords) * 0.5:
                            score += 5 * weight
                        
            except Exception as e:
                print(f"AI Inference Failed: {e}")
        else:
             # Fallback
            for s in relevant_sources:
                 score += 10

        return {
            "score": int(round(max(0, min(100, score)))), 
            "high_trust_count": high_trust_count, 
            "debunked": False, # We rely on score now
            "relevant_sources": relevant_sources[:7],
            "ai_logs": ai_logs
        }

    def _generate_verdict(self, score: int, high_trust: int, debunked: bool) -> Dict:
        if debunked:
            return {"verdict": "False", "confidence": 99} # Almost certain
        
        # FIXED LOGIC: 
        # score 0-30: Unverified (We simply didn't find enough info)
        # score 30-50: Possibly True (Weak evidence)
        # score 50-80: Likely True (Good evidence)
        # score 80+: True (Strong evidence)
        
        # Casting confidence to int to prevent Pydantic errors
        if score >= 80:
            return {"verdict": "True", "confidence": int(min(99, score))}
        elif score >= 60:
            return {"verdict": "Likely True", "confidence": int(score)}
        elif score >= 40:
             return {"verdict": "Possibly True", "confidence": int(score)}
        elif score >= 20: 
             return {"verdict": "Unverified", "confidence": int(score)} # Low confidence
        else:
             # Very low score (0-20) -> Unverified / Insufficient Data
             # To be "False", we usually need a Debunk. 
             # But if score is 0, we shouldn't say "False" with 100% confidence.
             return {"verdict": "Unverified", "confidence": 20}

    def _generate_reasoning(self, score_data, verdict_data, extraction) -> str:
        if score_data['debunked']:
            return "This claim has been officially debunked by fact-checking organizations."
        
        if verdict_data['verdict'] in ["True", "Likely True"]:
            return f"Confirmed by {score_data['high_trust_count']} high-trust sources matching '{extraction['event']}'."
        
        if verdict_data['verdict'] == "Unverified":
            return "Found some mentions but lacking confirmation from high-trust sources."
            
        return "Lack of credible evidence found to support this claim."

    def _extract_domain(self, url: str) -> str:
        try:
            return url.split('/')[2]
        except:
            return "unknown"
