import { hosted } from './runtime';
import type { InferenceSession } from 'onnxruntime-web';

type Runtime = typeof import('onnxruntime-web');
type Progress = (message: string) => void;
const SIZE = 448;
const PIXELS = SIZE ** 2;
const CUTOFF = 2.0797;
const assets = '/video-assets/';
let runtime: Runtime;
let loading: Promise<InferenceSession> | undefined;
let inUse = false;

function median(values: number[]) {
  const a = [...values].sort((x, y) => x - y);
  return (a[a.length / 2 - 1] + a[a.length / 2]) / 2;
}

export function summarizeVideo(scores: number[]) {
  if (scores.length !== 16 || !scores.every(Number.isFinite)) throw Error('Incomplete video check.');
  const count = scores.filter(s => s > CUTOFF).length;
  const quarters = [0, 4, 8, 12].map(i => median(scores.slice(i, i + 4)) > CUTOFF);
  const strong = median(scores) > CUTOFF && quarters.filter(Boolean).length >= 3;
  const label = strong ? 'Strong AI-generation signals'
    : count || median(scores) > -0.0452 ? 'Inconclusive' : 'No strong AI-generation signals';
  return { count, quarters, label, percentage: Math.round(100 * count / scores.length) };
}

async function score(session: InferenceSession, values: Float32Array) {
  const input = new runtime.Tensor('float32', values, [1, 3, SIZE, SIZE]);
  try {
    const result = await session.run({ pixel_values: input });
    try {
      const n = Number(result.logit.data[0]);
      if (!Number.isFinite(n)) throw Error('Invalid model output.');
      return n;
    } finally { Object.values(result).forEach(t => t.dispose()); }
  } finally { input.dispose(); }
}

async function loadModel() {
  const gpu = (navigator as Navigator & {gpu?: {requestAdapter(): Promise<{isFallbackAdapter?: boolean; info?: {isFallbackAdapter?: boolean}} | null>}}).gpu;
  const adapter = await gpu?.requestAdapter();
  if (!adapter || adapter.isFallbackAdapter || adapter.info?.isFallbackAdapter) {
    throw Error('Hardware WebGPU is required. Try Chrome with graphics acceleration enabled.');
  }
  if (!runtime) {
    await new Promise<void>((resolve, reject) => {
      const script = document.createElement('script');
      script.onload = () => resolve();
      script.onerror = () => reject(Error('The video runtime is unavailable on this server.'));
      script.src = assets + 'ort.webgpu.min.js';
      document.head.appendChild(script);
    });
    runtime = (window as Window & {ort?: Runtime}).ort!;
    runtime.env.wasm.numThreads = 1;
    runtime.env.wasm.wasmPaths = new URL(assets, location.origin).href;
  }
  const session = await runtime.InferenceSession.create(assets + 'frames.onnx', { executionProviders: ['webgpu'] });
  try {
    const probe = Float32Array.from({ length: 3 * PIXELS }, (_, i) => (i % 251) / 125 - 1);
    if (Math.abs(await score(session, probe) + 3.55314374) > 0.01) throw Error('Model self-check failed.');
    return session;
  } catch (err) { await session.release(); throw err; }
}

function mediaEvent(video: HTMLVideoElement, type: 'loadeddata' | 'seeked', signal: AbortSignal) {
  return new Promise<void>((resolve, reject) => {
    const timer = window.setTimeout(fail, 15000);
    function clean() {
      clearTimeout(timer);
      video.removeEventListener(type, ready);
      video.removeEventListener('error', fail);
      signal.removeEventListener('abort', fail);
    }
    function ready() { clean(); resolve(); }
    function fail() { clean(); reject(Error('Could not decode this video. Try an H.264 MP4 file.')); }
    video.addEventListener(type, ready);
    video.addEventListener('error', fail);
    signal.addEventListener('abort', fail);
  });
}

export async function screenVideo(blob: Blob, progress: Progress, signal: AbortSignal) {
  if (inUse) throw Error('A video check is already running.');
  if (!blob.size || blob.size > 50 * 1024 * 1024) throw Error('Select a nonempty video up to 50 MB.');
  signal.throwIfAborted();
  inUse = true;
  const video = document.createElement('video');
  const url = URL.createObjectURL(blob);
  try {
    video.muted = true;
    video.preload = 'auto';
    const ready = mediaEvent(video, 'loadeddata', signal);
    video.src = url;
    await ready;
    if (!Number.isFinite(video.duration) || video.duration < 1) throw Error('Choose a video at least one second long.');
    const w = video.videoWidth, h = video.videoHeight, d = Math.min(w, h);
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = SIZE;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    if (!ctx || !d) throw Error('Cannot read video frames.');
    progress('Preparing GPTTrace and checking your GPU…');
    const session = await (loading ??= loadModel().catch(err => { loading = undefined; throw err; }));
    const pixels = new Float32Array(3 * PIXELS);
    const scores: number[] = [];
    for (let j = 0; j < 16; j++) {
      signal.throwIfAborted();
      progress('Checking frame ' + (j + 1) + ' of 16…');
      const seek = mediaEvent(video, 'seeked', signal);
      video.currentTime = (video.duration - .04) * j / 15;
      await seek;
      ctx.drawImage(video, (w-d)/2, (h-d)/2, d, d, 0, 0, SIZE, SIZE);
      const data = ctx.getImageData(0, 0, SIZE, SIZE).data;
      for (let i=0; i<PIXELS; i++) for (let k=0; k<3; k++) pixels[k*PIXELS+i] = data[4*i+k]/127.5-1;
      try { scores.push(await score(session, pixels)); }
      catch { loading = undefined; await session.release(); throw Error('GPU inference failed. Retry in Chrome.'); }
    }
    signal.throwIfAborted();
    return summarizeVideo(scores);
  } finally {
    video.removeAttribute('src');
    video.load();
    URL.revokeObjectURL(url);
    inUse = false;
  }
}

export async function getPublicVideo(value: string, signal: AbortSignal) {
  let u: URL;
  try { u = new URL(value); } catch { throw Error('Enter a full HTTPS video link.'); }
  if (u.protocol !== 'https:' || u.username || u.password || u.port) throw Error('Use a public HTTPS video link.');
  const timeout = AbortSignal.any([signal, AbortSignal.timeout(75000)]);
  const direct = /\.(mp4|webm|mov)$/i.test(u.pathname);
  if (hosted && !/\.mp4$/i.test(u.pathname))
    throw Error('Use a direct HTTPS MP4 or a supported public post URL.');
  if (direct) {
    const res = await fetch(u, {credentials:'omit', referrerPolicy:'no-referrer', redirect:'error', signal:timeout});
    if (!res.ok || !res.body) throw Error('The host did not provide a readable video.');
    const mime = res.headers.get('content-type')?.split(';')[0].trim().toLowerCase();
    if (hosted && mime && !['video/mp4','application/octet-stream'].includes(mime)) {
      await res.body.cancel();
      throw Error('This link returned a page or unsupported file. Choose a direct MP4.');
    }
    const reader = res.body.getReader();
    const parts: BlobPart[] = [];
    let size = 0;
    while (true) {
      const {value, done} = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > (hosted ? 50_000_000 : 50 * 1024 * 1024)) { await reader.cancel(); throw Error('Video exceeds 50 MB.'); }
      parts.push(value);
    }
    return new Blob(parts, {type: res.headers.get('content-type') || 'video/mp4'});
  }
  const form = new FormData();
  form.set('url', value);
  const response = await fetch('/analyze/public-video', {method:'POST',body:form,headers:{'X-TrustCheck':'video'},signal:timeout});
  if (!response.ok) {
    const detail = (await response.json().catch(() => null))?.detail;
    throw Error(typeof detail === 'string' ? detail : 'This post is unavailable.');
  }
  return response.blob();
}
