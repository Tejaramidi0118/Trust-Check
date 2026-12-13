import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';

type Review = {summary: string; claims: string[]};

export function YouTubeReview({ videoId, disabled }: {videoId: string; disabled: boolean}) {
  const [available,setAvailable] = useState<boolean>();
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/youtube', {signal: AbortSignal.any([controller.signal, AbortSignal.timeout(6000)]), cache:'no-store'})
      .then(r=>r.ok ? r.json() : null)
      .then(data=>{if (!controller.signal.aborted) setAvailable(data?.enabled === true);})
      .catch(()=>{if (!controller.signal.aborted) setAvailable(false);});
    return ()=>controller.abort();
  },[]);
  const { session } = useAuth();
  const [result, setResult] = useState<Review>();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const job = useRef<AbortController>();
  useEffect(() => () => job.current?.abort(), []);

  async function review() {
    if (busy || result) return;
    const controller = new AbortController();
    job.current = controller;
    setBusy(true);
    setError('');
    try {
      if (!session) throw Error('Sign in or continue as guest to review a video.');
      const response = await fetch('/api/youtube', {
        method: 'POST', headers: {Authorization: 'Bearer ' + session.access_token},
        body: new URLSearchParams({video_id: videoId}),
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(65000)]),
      });
      const data = await response.json().catch(() => null);
      if (!response.ok || !data?.summary || !Array.isArray(data.claims))
        throw Error(typeof data?.detail === 'string' ? data.detail : 'YouTube review is unavailable.');
      if (!controller.signal.aborted) setResult(data);
    } catch (e) {
      if (!controller.signal.aborted) setError(e instanceof Error ? e.message : 'Please try again.');
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  if (!available) return <p role="status" className="text-sm text-slate-700">{available===undefined ?
    'Checking YouTube review availability…' : 'YouTube content review is unavailable. You can still screen an MP4 below.'}</p>;
  return <section className="space-y-3 rounded-xl border border-blue-200 bg-blue-50/60 p-4 text-sm">
    <h3 className="font-semibold">YouTube content review · Gemini</h3>
    <p>Send this public YouTube link to Google to review up to the first 60 seconds. This checks what the clip says. It cannot detect AI generation.</p>
    {!result && <Button type="button" disabled={disabled || busy} onClick={review}>
      {busy ? 'Reviewing…' : 'Review YouTube video'}
    </Button>}
    {error && <p role="alert" className="text-amber-900">{error}</p>}
    {result && <div className="space-y-3 break-words" aria-live="polite">
      <p>{result.summary}</p>
      <h4 className="font-semibold">{result.claims.length ? 'Claims to verify independently' : 'No checkable claims identified'}</h4>
      {result.claims.map(claim => <div key={claim} className="rounded-lg bg-white p-3">
        <p>{claim}</p>
        <Link className="mt-2 inline-block font-semibold text-blue-800 underline" to="/verify-claim" state={{claim}}>Check this claim →</Link>
      </div>)}
    </div>}
  </section>;
}
