"""Pipe a Chrome request through the actual FastAPI routes without starting a server."""
import json
import os
import sys
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from api import claim, youtube
from backend import youtube_review

request = json.load(sys.stdin)
headers = {'Authorization': request['authorization']}
assert headers['Authorization'] == 'Bearer test'
statement = 'Apollo 11 landed on the Moon in July 1969.'
if request['path'] == '/api/youtube':
    mode = request['mode']
    response = Mock(status_code=429 if mode == 'quota' else 200)
    message = json.dumps({'summary':'A historical account of Apollo 11.', 'claims':[statement]})
    response.json.return_value = {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':message}]}}]}
    with patch.dict(os.environ, {'GEMINI_API_KEY':'fixture' if mode != 'missing' else ''}), \
            patch.object(youtube_review,'authorize_claim'), \
            patch.object(youtube_review.requests,'post',return_value=response) as post:
        result = TestClient(youtube.app).post(request['path'],data=request['data'],headers=headers)
        assert post.call_count == (0 if mode=='missing' else 1)
else:
    assert request['path']=='/api/claim' and request['data']=={'text':statement}
    def assess(system, payload, notices):
        if 'sources' in payload:
            return {f"source_{item['id']}": {'verdict':'INSUFFICIENT','reason':'Test assessment only.'}
                    for item in payload['sources']}
        return None
    def mock_search(query, notices):
        return [{'url':'https://example.org/report','title':'Report','published_at':None,
                 'snippet':'Test excerpt','_article':'A longer article. '*750}]
    with patch.object(claim,'authorize_claim'), patch.object(claim.HostedVerifier,'_llm',side_effect=assess), \
            patch.dict(os.environ, {'GNEWS_API_KEY':''}):
        if os.getenv('TEST_LIVE_TAVILY') == '1':
            result = TestClient(claim.app).post(request['path'],data=request['data'],headers=headers)
        else:
            with patch.object(claim.HostedVerifier,'_search_sources',side_effect=mock_search):
                result = TestClient(claim.app).post(request['path'],data=request['data'],headers=headers)
    assert '_article' not in result.text
print(json.dumps({'status':result.status_code, 'json':result.json()}))
