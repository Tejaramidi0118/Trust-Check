import { useEffect, useState } from 'react';
import { Button } from '@/components/ui/button';

// Runs only on request, on a separate decoder so the user's playback position is preserved.
export function FrameReview({ file, seek }: {file: Blob; seek: (time:number)=>void}) {
  const [open,setOpen] = useState(false);
  const [frames,setFrames] = useState<{url:string;time:number}[]>([]);
  const [failed,setFailed] = useState(false);
  useEffect(() => {
    setFrames([]);
    setFailed(false);
    if (!open) return;
    const video = document.createElement('video');
    const url = URL.createObjectURL(file);
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    let i = 0;
    const timer = window.setTimeout(fail, 20000);
    function stop() {
      clearTimeout(timer);
      video.onloadeddata = video.onseeked = video.onerror = null;
      video.removeAttribute('src');
      video.load();
      URL.revokeObjectURL(url);
    }
    function fail() { stop(); setFailed(true); }
    function next() {
      if (i === 8) return stop();
      if (!Number.isFinite(video.duration) || video.duration <= 0) return fail();
      video.currentTime = (i + 0.5) * video.duration / 8;
    }
    video.muted = true;
    video.playsInline = true;
    video.onloadeddata = next;
    video.onerror = fail;
    video.onseeked = () => {
      if (!ctx || !video.videoWidth) return fail();
      const scale = 240 / Math.max(video.videoWidth,video.videoHeight);
      canvas.width = Math.max(1,Math.round(video.videoWidth * scale));
      canvas.height = Math.max(1,Math.round(video.videoHeight * scale));
      ctx.drawImage(video,0,0,canvas.width,canvas.height);
      const frame = {url:canvas.toDataURL('image/jpeg',0.8), time:video.currentTime};
      setFrames(prev=>[...prev,frame]);
      i++;
      next();
    };
    video.src = url;
    return stop;
  },[file,open]);
  return <div className="space-y-2">
    <Button variant="outline" type="button" aria-expanded={open} onClick={()=>setOpen(!open)}>
      {open?'Close frame review':'Inspect frames on this device'}
    </Button>
    {open && <>
      <p role="status" className="text-sm text-slate-600">{failed?'Unable to decode this file. Try H.264 MP4.':
        `Manual review · ${frames.length}/8 frames. Select a frame to jump to it. Frame review runs locally without an AI verdict.`}</p>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">{frames.map(f=>
        <button key={f.time} type="button" onClick={()=>seek(f.time)} className="rounded-lg border bg-slate-50 p-1 text-xs text-blue-800">
          <img src={f.url} alt="" className="mb-1 h-24 w-full rounded object-contain"/>{f.time.toFixed(2)} s
        </button>)}</div>
    </>}
  </div>;
}
