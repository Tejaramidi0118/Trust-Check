"""Single-process demo limits. Session validation includes anonymous Supabase users."""
from collections import deque
from pathlib import Path
from threading import Lock
from time import monotonic
import os
import requests
from dotenv import dotenv_values
from fastapi import HTTPException, Request

_config = dotenv_values(Path(__file__).resolve().parents[1] / '.env')
_url = os.getenv('VITE_SUPABASE_URL') or _config.get('VITE_SUPABASE_URL')
_key = os.getenv('VITE_SUPABASE_PUBLISHABLE_KEY') or _config.get('VITE_SUPABASE_PUBLISHABLE_KEY')
_recent = deque()
_lock = Lock()


def authorize_claim(request: Request):
    auth = request.headers.get('authorization', '')
    if not auth.startswith('Bearer ') or not auth[7:].strip():
        raise HTTPException(401, 'Sign in or continue as a guest to verify claims.')
    if not _url or not _key:
        raise HTTPException(503, 'Session verification is not configured.')
    try:
        response = requests.get(_url.rstrip('/') + '/auth/v1/user',
                                headers={'apikey': _key, 'Authorization': auth},
                                timeout=6, allow_redirects=False)
        if response.status_code in (401, 403):
            raise HTTPException(401, 'Your session expired. Please sign in again.')
        uid = response.json().get('id') if response.status_code == 200 else None
    except (requests.RequestException, ValueError, AttributeError):
        uid = None
    if not uid:
        raise HTTPException(503, 'Unable to validate your session. Please retry shortly.')
    with _lock:
        now = monotonic()
        while _recent and now - _recent[0][0] >= 3600:
            _recent.popleft()
        if len(_recent) >= 30 or sum(u == uid and now - t < 60 for t, u in _recent) >= 3:
            raise HTTPException(429, 'Claim check limit reached. Please try again later.')
        _recent.append((now, uid))
