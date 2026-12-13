import {canConnect, disconnectHF, hfStatus, hfToken} from './hfSession';

const space = 'https://tejaramidi-trustcheck-screening-pilot.hf.space';
const formats: Record<string, string> = {
  'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/avif': 'avif',
};
const labels = ['Strong AI-generation signals', 'Inconclusive', 'No strong AI-generation signals'];
class ScreeningError extends Error {}

function failure(message: string) {
  if (/quota|exceeded.*gpu/i.test(message))
    return new QuotaError(message);
  if (/rate.limit|429/i.test(message))
    return new ScreeningError('Hugging Face is limiting requests. Wait a few minutes before retrying.');
  if (/queue.*full|busy/i.test(message))
    return new ScreeningError('The free GPU queue is full. Please try again later.');
  if (/choose a readable|invalid file|file type/i.test(message))
    return new ScreeningError('The file could not be read. Use a still image up to 40 MP or a 1–60 second MP4 up to 4K with at least 16 frames.');
  return new ScreeningError('Hugging Face could not complete this check. Please try again later.');
}

export function parseVideo(value: unknown) {
  const r = value as Record<string, unknown>;
  const count = r?.flagged;
  if (r?.model !== 'GPTTrace' || r.sampled !== 16 || typeof count !== 'number' ||
      !Number.isInteger(count) || count < 0 || count > 16 ||
      r.percentage !== Math.round(100 * count / 16) || typeof r.label !== 'string' ||
      !labels.includes(r.label) || (count > 0 && r.label === labels[2]) ||
      (count < 8 && r.label === labels[0]))
    throw new ScreeningError('The video detector returned an invalid result.');
  return {count, percentage: Number(r.percentage), label: r.label, quarters: [] as boolean[]};
}

async function requestCheck(kind: 'image' | 'video', blob: Blob, signal: AbortSignal,
  progress: (text: string) => void, token?: string): Promise<unknown> {
  if (!blob.size || blob.size > 50_000_000) throw new ScreeningError('Choose a non-empty file up to 50 MB.');
  const ext = kind === 'image' ? formats[blob.type] : 'mp4';
  if (!ext) throw new ScreeningError('Choose a JPEG, PNG, WebP or AVIF image.');
  if (kind === 'video' && await blob.slice(4, 8).text() !== 'ftyp')
    throw new ScreeningError('ZeroGPU needs an MP4. Choose a compatible file.');
  const file = new File([blob], 'sample.' + ext, {type: kind==='image' ? blob.type : 'video/mp4'});
  const stop = AbortSignal.any([signal, AbortSignal.timeout(150000)]);
  stop.throwIfAborted();
  let cancel: (() => void) | undefined;
  let close: (() => void) | undefined;
  let abort: () => void;
  const stopped = new Promise<never>((_, reject) => {
    abort = () => {
      reject(new ScreeningError('The free GPU check timed out. Try again later.'));
      cancel?.();
    };
    stop.addEventListener('abort', abort, {once:true});
  });
  async function run() {
    progress('Connecting to Hugging Face…');
    const {Client, handle_file} = await import('@gradio/client');
    stop.throwIfAborted();
    const client = await Client.connect(space, {headers:token ? {Authorization:'Bearer '+token} : {},credentials:'omit', record_history:false, events:['data','status']});
    if (stop.aborted) { client.close(); stop.throwIfAborted(); }
    close = () => client.close();
    // Gradio's close() stops its streams but does not abort an in-flight upload.
    const send = client.fetch.bind(client);
    client.fetch = (input, init) => {
      const url = new URL(input instanceof Request ? input.url : String(input), space);
      if (url.origin !== space) throw failure('');
      if (/\/(upload|queue\/join)$/.test(url.pathname)) {
        return send(input, {...init, signal: init?.signal ? AbortSignal.any([stop, init.signal]) : stop});
      }
      return send(input, init);
    };
    progress('Sending file to ZeroGPU…');
    const job = client.submit('/screen_' + kind, [handle_file(file)]);
    cancel = () => { void job.cancel().catch(() => undefined); };
    for await (const event of job) {
      stop.throwIfAborted();
      if (event.type === 'data') return event.data[0];
      if (event.type === 'status') {
        if (event.stage === 'error') throw failure(String(event.message));
        progress(event.stage === 'pending' ? 'Waiting for a free GPU…' : 'Checking on ZeroGPU…');
      }
    }
    throw failure('');
  }
  try {
    return await Promise.race([run(), stopped]);
  } catch (e) {
    throw e instanceof ScreeningError ? e : failure(e instanceof Error ? e.message : String(e));
  } finally {
    stop.removeEventListener('abort', abort);
    close?.();
  }
}

class QuotaError extends ScreeningError {
  readonly until: number;
  constructor(message: string) {
    const duration = message.match(/(?:retry|try again|reset\w*)\s+(?:in|after)\s+((?:\d+\s*[hms]\s*)+)/i);
    const clock = message.match(/(?:retry|try again|reset\w*)\s+(?:in|after)\s+(\d{1,2}):(\d{2}):(\d{2})/i);
    const seconds = clock ? Number(clock[1])*3600+Number(clock[2])*60+Number(clock[3]) : [...(duration?.[1] || '').matchAll(/(\d+)\s*([hms])/gi)]
      .reduce((total,m) => total+Number(m[1])*({h:3600,m:60,s:1}[m[2].toLowerCase()]||1),0);
    const until = Date.now()+Math.min(seconds || 60,86400)*1000;
    super('Free ZeroGPU usage is temporarily exhausted. '+(seconds
      ? 'Try after '+new Date(until).toLocaleString()+'. '
      : 'Try later. ')+(hfStatus().name ? 'Your account has reached its limit.' :
          canConnect ? 'Connect your free Hugging Face account above to use its quota.' :
          'You can also sign in on the Hugging Face Space and check the file there.'));
    this.until=until;
  }
}

// Per-workspace memory only. Never retain raw media or credentials with a result.
const results = new Map<string,{expires:number;data:unknown}>();
const limits = new Map<string,QuotaError>();
let epoch=0;
let active=false;

export function resetScreening() {
  epoch++;
  results.clear();
  limits.clear();
  disconnectHF();
}

export async function remoteCheck(kind:'image'|'video',blob:Blob,signal:AbortSignal,
  progress:(message:string)=>void, onReuse:()=>void) {
  if (active) throw new ScreeningError('Finish the current check before starting another.');
  if (!blob.size || blob.size>50_000_000) throw new ScreeningError('Choose a non-empty file up to 50 MB.');
  active=true;
  const identity=epoch;
  const account=hfStatus().name;
  try {
    progress('Checking for an earlier result…');
    const digest=await crypto.subtle.digest('SHA-256',await blob.arrayBuffer());
    const key=kind+':'+Array.from(new Uint8Array(digest)).join('.');
    signal.throwIfAborted();
    if (identity!==epoch) throw new ScreeningError('Session changed.');
    const previous=results.get(key);
    if(previous && previous.expires>Date.now()) {
      onReuse();
      return previous.data;
    }
    const limit=limits.get(account);
    if(limit && limit.until>Date.now()) throw limit;
    const token=await hfToken();
    signal.throwIfAborted();
    if (account!==hfStatus().name || epoch!==identity) throw new ScreeningError('Your account changed. Start a new check.');
    const value=await requestCheck(kind,blob,signal,progress,token);
    signal.throwIfAborted();
    if (epoch!==identity) throw new ScreeningError('Session changed.');
    const record=value as Record<string,unknown>;
    if (kind==='video') parseVideo(value);
    else if(record?.model!=='Frontier' || typeof record.label!=='string' ||
      !['Likely real','Likely AI','Inconclusive'].includes(record.label))
      throw new ScreeningError('The image detector returned an invalid result.');
    if(results.size>=32) results.delete(results.keys().next().value);
    const data = kind==='image' ? {model:record.model,label:record.label} :
      {model:record.model,label:record.label,percentage:record.percentage,flagged:record.flagged,sampled:record.sampled};
    results.set(key,{expires:Date.now()+1800000,data});
    return value;
  } catch(e) {
    if (e instanceof QuotaError && epoch===identity) limits.set(account,e);
    throw e;
  } finally {active=false;}
}
