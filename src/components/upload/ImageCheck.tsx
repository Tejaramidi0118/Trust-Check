import { remoteCheck } from '@/lib/zeroGpu';
import { ProcessingMode } from './ProcessingMode';
import { useEffect, useRef, useState } from 'react';
import { Loader2, ScanLine } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useCapabilities } from '@/hooks/useCapabilities';
import { supabase } from '@/integrations/supabase/client';

const outcomes = {
  'Likely real': 'The image resembles photographs in the evaluation set. Edits are still possible.',
  'Likely AI': 'The model found patterns associated with AI generation. Digital art can also trigger this result.',
  'Inconclusive': 'The model cannot reliably distinguish between the two. Check the original source and context.',
};

export function ImageCheck({ source }: { source: File | string }) {
  const { data, isLoading } = useCapabilities();
  const [reused,setReused] = useState(false);
  const [cloud,setCloud] = useState(true);
  const [status,setStatus] = useState('');
  const job = useRef<AbortController>();
  useEffect(() => () => job.current?.abort(), []);
  const busy = !!status;
  const [error, setError] = useState('');
  const [result, setResult] = useState<{source: File | string; label: keyof typeof outcomes}>();
  const label = result?.source === source ? result.label : undefined;

  async function check() {
    const task = new AbortController();
    job.current = task;
    setReused(false);
    setStatus('Reading image…');
    setError('');
    setResult(undefined);
    try {
      const image = typeof source === 'string'
        ? (await supabase.storage.from('media-files').download(source)).data
        : source;
      if (!image) throw new Error('Unable to retrieve this saved image. Try the original file on the upload page.');
      if (image.size > 50 * 1024 * 1024) throw new Error('Choose an image up to 50 MB.');
      task.signal.throwIfAborted();
      let payload;
      if (cloud) {
        payload = await remoteCheck('image',image,task.signal,setStatus,()=>setReused(true));
      } else {
        setStatus('Checking locally…');
        const response = await fetch('/analyze/frontier', {
          method: 'POST', headers: { 'X-TrustCheck': 'image' }, body: image,
          signal: AbortSignal.any([task.signal,AbortSignal.timeout(60000)]),
        });
        payload = await response.json();
        if (!response.ok) throw new Error(payload.detail || 'Image check unavailable.');
      }
      task.signal.throwIfAborted();
      if (typeof payload?.label !== 'string' || payload.model !== 'Frontier' || !Object.prototype.hasOwnProperty.call(outcomes, payload.label)) throw new Error('No usable prediction returned.');
      setResult({ source, label: payload.label });
    } catch (e) {
      if (!task.signal.aborted) setError(e instanceof Error ? e.message : 'Unable to check image. Please retry.');
    } finally {
      setStatus('');
    }
  }

  return <div className="my-4 min-w-0 max-w-2xl space-y-3 rounded-xl border border-blue-200 bg-blue-50/60 p-4">
    <ProcessingMode kind="image" cloud={cloud} busy={busy} change={v=>{setCloud(v);setResult(undefined);setError('');}}/>
    <Button type="button" disabled={busy || (!cloud && !data?.frontier)} onClick={check} className="w-full sm:w-auto">
      {busy ? <Loader2 className="mr-2 h-4 w-4 animate-spin"/> : <ScanLine className="mr-2 h-4 w-4"/>}
      {busy ? 'Checking image…' : label ? 'Check again' : 'Check image'}
    </Button>
    {busy && <Button type="button" variant="outline" onClick={()=>job.current?.abort()}>Cancel</Button>}
    <div role="status"  aria-live="polite">
      {status}
      {label && <>{reused && <p className="text-xs">Reused a recent result. No GPU time used.</p>}<p className="text-xl font-semibold text-blue-900">{label}</p><p className="mt-1 text-sm">{outcomes[label]}</p></>}
      {!cloud && !isLoading && !data?.frontier && <p className="text-sm">Frontier is unavailable. No prediction was made.</p>}
    </div>
    {error && <p role="alert" className="text-sm text-red-800">{error}</p>}
    <p className="text-xs leading-5 text-slate-600">Results are temporary. Compression and artwork can mislead the model.</p>
  </div>;
}

export function QuickImageCheck() {
  const [file, setFile] = useState<File>();
  const [preview, setPreview] = useState('');
  useEffect(() => {
    if (!file) return;
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  return <section className="workspace-hero p-6 sm:p-8">
    <span className="eyebrow">FRONTIER / EXPERIMENTAL</span>
    <h2 className="mt-3 text-2xl font-semibold">Image detection</h2>
    <p className="my-3 text-sm leading-6 text-muted-foreground">Check a photo for signs of AI generation without saving it to a case. Choose a JPEG, PNG, WebP or AVIF up to 50 MB.</p>
    <input type="file" aria-label="Choose image" accept="image/jpeg,image/png,image/webp,image/avif" onChange={e => setFile(e.target.files?.[0])}
      className="max-w-full text-sm file:mr-3 file:cursor-pointer file:rounded-xl file:border-0 file:bg-primary file:px-5 file:py-3 file:font-semibold file:text-white"/>
    {file && <div className="mt-4 grid items-center gap-4 sm:grid-cols-[minmax(0,1fr)_1.5fr]">
      <img className="max-h-56 w-full rounded-xl object-contain" src={preview || undefined} alt={file.name}/>
      <ImageCheck key={preview} source={file}/>
    </div>}
  </section>;
}
