import { hosted } from '@/lib/runtime';
import {useSyncExternalStore} from 'react';
import {canConnect, connectHF, disconnectHF, hfStatus, subscribeHF} from '@/lib/hfSession';

export function ProcessingMode({cloud, busy, change, kind}: {
  cloud: boolean; busy: boolean; change: (cloud:boolean)=>void; kind:'image'|'video';
}) {
  const account=useSyncExternalStore(subscribeHF,hfStatus);
  return <div className="space-y-2">
    <div role="group" aria-label={kind + ' processing'} className="inline-flex flex-wrap gap-1 rounded-xl bg-slate-100 p-1">
      {(hosted ? [true] : [true,false]).map(remote => <button type="button" key={String(remote)} disabled={busy}
        aria-pressed={cloud===remote} onClick={()=>{if (cloud!==remote) change(remote);}}
        className={'rounded-lg px-3 py-2 text-sm font-medium disabled:opacity-60 '+(cloud===remote?'bg-blue-700 text-white':'text-slate-700 hover:bg-white')}>
        {remote?'Free ZeroGPU':'Local'}</button>)}
    </div>
    <p className="text-xs leading-5 text-slate-600">{cloud
      ? 'Checking sends this '+kind+' to Hugging Face, where it may be temporarily cached. Use non-sensitive files only. This tab reuses matching results for 30 minutes. Free usage limits apply.'
      : kind==='image' ? 'Frontier runs on the local server.' : 'WebGPU required. The first local check downloads a 634 MB model to this browser.'}</p>
    {cloud && canConnect && <div className="text-xs leading-5 text-slate-700">
      {account.name ? <>Connected as <strong className="break-all">{account.name}</strong> for this tab · </> : account.pending ? 'Waiting for sign-in… ' : 'Shared guest quota · '}
      <button type="button" disabled={busy} className="font-semibold text-blue-700 underline underline-offset-2"
        onClick={account.name || account.pending ? disconnectHF : connectHF}>
        {account.name ? 'Disconnect' : account.pending ? 'Cancel sign-in' : 'Connect free Hugging Face account'}
      </button>
      {account.error && <p role="alert">{account.error}</p>}
    </div>}
  </div>;
}
