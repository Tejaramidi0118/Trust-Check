import { YouTubeReview } from './YouTubeReview';
import { hosted } from '@/lib/runtime';
import { socialPost } from '@/lib/socialPost';
import { remoteCheck, parseVideo } from '@/lib/zeroGpu';
import { ProcessingMode } from './ProcessingMode';
import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Film, Link2, Loader2, ScanLine } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { supabase } from '@/integrations/supabase/client';
import { getPublicVideo, screenVideo } from '@/lib/videoCheck';

export function VideoCheck({ savedPath }: { savedPath?: string }) {
  const [reused,setReused] = useState(false);
  const [cloud,setCloud] = useState(true);
  const [linked, setLinked] = useState(false);
  const [url, setUrl] = useState('');
  const [file, setFile] = useState<Blob>();
  const [status, setStatus] = useState('');
  const [error, setError] = useState('');
  const [result, setResult] = useState<ReturnType<typeof parseVideo>>();
  const reference = linked ? socialPost(url) : undefined;
  const post = hosted ? reference : undefined;
  const youtubeId = reference?.name === 'YouTube' ? new URL(reference.href).searchParams.get('v') : null;
  const job = useRef<AbortController>();
  const player = useRef<HTMLVideoElement>(null);
  useEffect(() => () => job.current?.abort(), []);
  useEffect(() => {
    const el = player.current;
    if (!file || !el) return;
    const src = URL.createObjectURL(file);
    el.src = src;
    return () => {
      el.pause();
      el.removeAttribute('src');
      el.load();
      URL.revokeObjectURL(src);
    };
  }, [file]);

  function reset(next?: Blob) {
    setError(''); setResult(undefined); setFile(next);
  }

  async function check() {
    const task = new AbortController();
    job.current = task;
    setReused(false);
    setError(''); setResult(undefined);
    setStatus(linked ? 'Retrieving public video…' : 'Reading video…');
    try {
      let video = file;
      if (!video && savedPath) {
        const { data } = await supabase.storage.from('media-files').download(savedPath);
        if (!data) throw Error('Unable to retrieve this saved video.');
        video = data;
      }
      if (!video && linked && !post) video = await getPublicVideo(url.trim(), task.signal);
      if (!video) throw Error('Choose a video.');
      task.signal.throwIfAborted();
      setFile(video);
      const outcome = cloud ? parseVideo(await remoteCheck('video',video,task.signal,setStatus,()=>setReused(true))) : await screenVideo(video, setStatus, task.signal);
      if (!task.signal.aborted) setResult(outcome);
    } catch (e) {
      const message = e instanceof Error ? e.message : '';
      if (!task.signal.aborted) setError(cloud ? (e instanceof TypeError ? 'Could not retrieve this video. Try an MP4 file.' : message || 'ZeroGPU is unavailable.') : e instanceof TypeError || message.length > 190 || !message || /backend found|wasm|failed to fetch/i.test(message)
        ? 'Unable to load this video or model. Try a local MP4 in Chrome with hardware acceleration.' : message);
    } finally { setStatus(''); }
  }

  return <section className="forensic-card min-w-0 space-y-4 p-5 sm:p-8">
    <div><span className="eyebrow">GPTTRACE V8 / EXPERIMENTAL</span>
      <h2 className="mt-2 text-2xl font-semibold">{savedPath ? 'Check saved video' : 'Video & link verification'}</h2>
      <p className="mt-2 text-sm leading-6 text-muted-foreground">Look for signs of AI generation in 16 sampled frames. Short edits, face swaps and AI continuations can be missed. Audio and captions are separate.</p>
    </div>
    <ProcessingMode kind="video" cloud={cloud} busy={!!status} change={v=>{setCloud(v);setError('');setResult(undefined);}}/>
    {!savedPath && <>
      <div className="flex w-fit rounded-xl bg-slate-100 p-1">
        {[false,true].map(mode => <Button key={String(mode)} type="button" disabled={!!status} aria-pressed={linked===mode}
          variant={linked===mode?'default':'ghost'} onClick={()=>{ if (mode!==linked) {reset(); setLinked(mode);} }}>
          {mode?<Link2 size={16}/>:<Film size={16}/>}{mode?'Paste link':'Video file'}</Button>)}
      </div>
      {linked ? <div className="space-y-2">
        <Input type="url" aria-label="Video URL" maxLength={2048} disabled={!!status} value={url} onChange={e=>{reset();setUrl(e.target.value);}} placeholder="https://…"/>
        <p className="text-xs leading-5 text-muted-foreground"> {hosted
          ? 'Paste a direct HTTPS MP4 link that allows browser access. Review public YouTube links with Gemini. For GPTTrace detection on social posts, attach an authorized MP4.'
          : 'YouTube, Instagram, X/Twitter or a direct HTTPS video. Public posts are retrieved through the local server. Some previews have no audio. Direct links require browser access. Use only videos you have permission to check.'}</p>
        {youtubeId && <YouTubeReview key={youtubeId} videoId={youtubeId} disabled={!!status}/> }
        {post && <div className="space-y-3 rounded-xl border border-blue-200 bg-blue-50 p-4 text-sm">
          <a href={post.href} target="_blank" rel="noopener noreferrer" className="font-semibold text-blue-800 underline">Open original {post.name} post ↗</a>
          <p>For GPTTrace, attach an authorized MP4 to compare with the post. Only the attached video is screened. TrustCheck cannot confirm that it matches the post.</p>
          <input key={url} type="file" aria-label="Attach MP4" accept="video/mp4" disabled={!!status}
            className="w-full min-w-0" onChange={e=>reset(e.target.files?.[0])}/>
        </div>}
      </div> : <input type="file" aria-label="Choose video" accept={cloud?'video/mp4':'video/mp4,video/webm,video/quicktime'} disabled={!!status}
        className="w-full min-w-0 text-sm file:mr-3 file:cursor-pointer file:rounded-xl file:border-0 file:bg-blue-50 file:px-4 file:py-3 file:font-semibold file:text-blue-700"
        onChange={e=>reset(e.target.files?.[0])}/>}
    </>}
    {file && <video ref={player} controls playsInline preload="metadata" className="max-h-72 w-full rounded-xl bg-slate-950"/>}
    <p className="text-xs leading-5 text-muted-foreground">{cloud?'MP4 · 1–60 seconds · at least 16 frames · up to 4K':'1 second or longer'} · Up to 50 MB. Results are temporary.</p>
    <div className="flex flex-wrap items-center gap-3">
      <Button type="button" disabled={!!status || (!savedPath && !(linked && !post ? url.trim() : file))} onClick={check}>
        {status?<Loader2 className="animate-spin" size={16}/>:<ScanLine size={16}/>}
        {status?'Checking…':post?'Check attached video':linked?'Check link':'Check video'}
      </Button>
      {status && <Button variant="outline" onClick={()=>{job.current?.abort();setStatus('Stopping…');}}>Cancel</Button>}
      <span role="status" className="text-sm text-blue-800">{status}</span>
    </div>
    {error && <div role="alert" className="rounded-xl bg-amber-50 p-4 text-sm text-amber-950">{error} No prediction was made.
      {linked && <button className="ml-2 font-semibold underline" onClick={()=>{reset();setLinked(false);}}>Choose a file instead</button>}</div>}
    {result && <div role="status" className="space-y-3 rounded-2xl border border-blue-200 bg-blue-50/70 p-5">
      {reused && <p className="text-xs">Reused a recent result. No GPU time used.</p>}
      <h3 className="text-lg font-semibold">{result.label}</h3>
      <p className="flex flex-wrap items-baseline gap-2"><strong className="text-4xl tracking-tight text-blue-700">{result.percentage}%</strong>
        <span className="text-sm">of sampled frames flagged ({result.count}/16)</span></p>
      {result.quarters.length > 0 && <div className="grid grid-cols-4 gap-1.5">{result.quarters.map((flag,i)=>
        <button key={i} className={'rounded-lg px-1 py-2 text-xs font-medium '+(flag?'bg-amber-100 text-amber-950':'bg-white text-slate-700')}
          onClick={()=>{const v=player.current;if(v && Number.isFinite(v.duration)) v.currentTime=i*v.duration/4;}}>
          {i*25}–{(i+1)*25}%<br/>{flag?'Flagged':'Low'}</button>)}</div>}
      <p className="text-xs leading-5 text-slate-700">{result.quarters.length > 0 && 'Select a quarter to review it. Each quarter uses the median of four scores. '}The percentage counts individual frames above the reference cutoff. It cannot tell you the probability a video is fake. Even 0% cannot establish authenticity.</p>
    </div>}
    <Link to="/verify-claim" className="inline-block text-sm font-medium text-primary">Check the caption or claim separately →</Link>
  </section>;
}
