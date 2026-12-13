import { useRef, useState } from 'react';
import { Upload, File, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { toast } from 'sonner';
import { ImageCheck } from './ImageCheck';
import { LocalImageReview } from './LocalImageReview';
export function MediaUploader({onUpload, disabled = false}: {onUpload?: (files: File[]) => void; caseId?: string; disabled?: boolean}) {
  const [files,setFiles] = useState<File[]>([]); const input = useRef<HTMLInputElement>(null);
  const update = (next: File[]) => {setFiles(next); onUpload?.(next);};
  const add = (incoming: FileList | null) => {
    if (!incoming || disabled) return;
    const valid = Array.from(incoming).filter(file => {const ok = /^(image|video|audio)\//.test(file.type) && file.size > 0 && file.size <= 50 * 1024 * 1024; if (!ok) toast.error(`${file.name}: choose image, video, or audio up to 50 MB.`); return ok;});
    update([...files,...valid]);
  };
  return <div className="space-y-4"><div onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();add(e.dataTransfer.files);}} className="rounded-2xl border-2 border-dashed border-blue-200 bg-blue-50/40 px-5 py-10 text-center"><Upload className="mx-auto mb-4 h-8 w-8 text-primary"/><h3 className="font-semibold">Bring your evidence into focus</h3><p className="mt-2 text-sm text-muted-foreground">Drop images, video, or audio here. Up to 50 MB each.</p><input ref={input} aria-label="Select media files" className="sr-only" type="file" multiple accept="image/*,video/*,audio/*" disabled={disabled} onChange={e=>{add(e.target.files);e.target.value='';}}/><Button type="button" variant="outline" className="mt-5 bg-white" disabled={disabled} onClick={()=>input.current?.click()}>Choose files</Button><p className="mt-4 text-xs text-muted-foreground">Files stay on your device until you check or save them.</p></div>{files.map((file,i)=><div key={`${file.name}-${i}`} className="rounded-xl border bg-white p-3"><div className="flex items-center gap-3"><File className="h-5 w-5 shrink-0 text-primary"/><div className="min-w-0 flex-1"><p className="truncate text-sm font-medium">{file.name}</p><p className="text-xs text-muted-foreground">{(file.size/1024/1024).toFixed(2)} MB · Selected</p></div><Button variant="ghost" size="icon" aria-label={`Remove ${file.name}`} disabled={disabled} onClick={()=>update(files.filter((_,j)=>j!==i))}><X size={16}/></Button></div>{file.type.startsWith('image/') && <><ImageCheck source={file}/><LocalImageReview file={file}/></>}</div>)}</div>;
}
