import { hosted } from './runtime';

// Never send the production client ID to the loopback callback or preview domains.
const clientId = hosted ? import.meta.env.VITE_HF_CLIENT_ID?.trim() : 'e9f4c6cc-d5bd-4963-8ad0-e2d24b9c9cf3';
const endpoint = 'https://huggingface.co';
export const canConnect = hosted
  ? Boolean(clientId && location.protocol === 'https:' && location.origin === import.meta.env.VITE_HF_ORIGIN)
  : location.origin === 'http://127.0.0.1:8108';
const callback = location.origin + '/auth/hf';
const encode = (bytes: Uint8Array) => btoa(String.fromCharCode(...bytes)).replace(/=/g,'').replace(/\+/g,'-').replace(/\//g,'_');
const random = () => encode(crypto.getRandomValues(new Uint8Array(32)));
type Session = {token: string; expires: number; name: string};
let session: Session | undefined;
let generation = 0;
const listeners = new Set<() => void>();
let view = {name:'', pending:false, error:''};
export const hfStatus = () => view;
export function subscribeHF(fn: () => void) {
  listeners.add(fn);
  return () => {listeners.delete(fn);};
}
function update(pending=false,error='') {
  view = {name:session?.name || '', pending, error};
  listeners.forEach(fn => fn());
}
let cancelLogin: (()=>void) | undefined;
export function disconnectHF() {
  generation++;
  cancelLogin?.();
  session = undefined;
  update();
}

async function freeProfile(token: string) {
  const response = await fetch(endpoint+'/api/whoami-v2',{
    headers:{Authorization:'Bearer '+token}, credentials:'omit', cache:'no-store',
    redirect:'error',signal:AbortSignal.timeout(12000)
  });
  if (!response.ok) throw Error('Reconnect Hugging Face to verify your free account.');
  const profile = await response.json();
  if (profile.isPro !== false || profile.type !== 'user' || !profile.name)
    throw Error('Only verified free personal plans can use connected checks here.');
  return profile.name as string;
}

export async function hfToken() {
  const current=session;
  if (!current) return;
  if (Date.now() >= current.expires) throw Error('Disconnect and reconnect your expired Hugging Face session.');
  if (await freeProfile(current.token) !== current.name || session !== current)
    throw Error('Your account changed. Start a new check.');
  return current.token;
}

export async function connectHF() {
  if (!canConnect || view.pending || session) return;
  const attempt=++generation;
  const popup=window.open('about:blank','_blank','popup,width=620,height=720');
  if (!popup) return update(false,'Allow the Hugging Face sign-in window and try again.');
  update(true);
  const state=random(), verifier=random();
  const channel=new BroadcastChannel('trustcheck-hf-'+state);
  try {
    const challenge=encode(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(verifier))));
    if (generation!==attempt) return;
    const params = new URLSearchParams({response_type:'code',client_id:clientId,scope:'openid profile',
      redirect_uri:callback,code_challenge_method:'S256',code_challenge:challenge,state});
    const code=await new Promise<string>((resolve,reject)=>{
      const timer=setTimeout(()=>reject(Error('Sign-in timed out.')),180000);
      cancelLogin=()=>{clearTimeout(timer);reject(Error('Sign-in cancelled.'));};
      channel.onmessage=({data})=>{
        if (data?.state !== state) return;
        clearTimeout(timer);
        if (typeof data.code!=='string' || !data.code) reject(Error('Hugging Face access was declined.'));
        else resolve(data.code);
      };
      popup.location.href=endpoint+'/oauth/authorize?'+params;
    });
    const response=await fetch(endpoint+'/oauth/token',{method:'POST',credentials:'omit',redirect:'error',
      signal:AbortSignal.timeout(15000),body:new URLSearchParams({grant_type:'authorization_code',
        code,client_id:clientId,redirect_uri:callback,code_verifier:verifier})});
    if (!response.ok) throw Error('Hugging Face could not complete sign-in.');
    const {access_token:token,expires_in:ttl}=await response.json();
    if (typeof token!=='string'|| !token) throw Error('Hugging Face did not return a session.');
    const name=await freeProfile(token);
    if (attempt===generation) {
      const lifetime=Math.min(Number(ttl)||3600,3600)*1000;
      session={name,token,expires:Date.now()+lifetime};
      setTimeout(()=>{if (generation===attempt) disconnectHF();},lifetime);
    }
  } catch(e) {
    if (attempt===generation) update(false,!(e instanceof Error) || e instanceof TypeError?'Could not reach Hugging Face.':e.message);
  } finally {
    channel.close();
    if (!popup.closed) popup.close();
    if (attempt===generation) {
      cancelLogin=undefined;
      if(view.pending) update();
    }
  }
}
