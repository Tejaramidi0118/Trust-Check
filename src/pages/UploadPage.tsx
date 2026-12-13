import { VideoCheck } from '@/components/upload/VideoCheck';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, Loader2, Plus } from 'lucide-react';
import { Header } from '@/components/layout/Header';
import { QuickImageCheck } from '@/components/upload/ImageCheck';
import { MediaUploader } from '@/components/upload/MediaUploader';
import { useCases } from '@/hooks/useCases';
import { useMediaFiles } from '@/hooks/useMediaFiles';
import { useStartAnalysis } from '@/hooks/useAnalysis';
import { useCapabilities } from '@/hooks/useCapabilities';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from '@/components/ui/select';
import { toast } from 'sonner';
export default function UploadPage() {
  const navigate=useNavigate(); const {cases,createCase}=useCases(); const {uploadMedia}=useMediaFiles(); const {startAnalysis}=useStartAnalysis();
  const capabilities=useCapabilities(); const enabled=capabilities.data?.media_screening === 'experimental';
  const [selectedCase,setSelectedCase]=useState(''); const [createNew,setCreateNew]=useState(false); const [title,setTitle]=useState(''); const [description,setDescription]=useState('');
  const [files,setFiles]=useState<File[]>([]); const [busy,setBusy]=useState(false); const [stage,setStage]=useState('');
  const submit=async()=>{
    if ((!createNew && !selectedCase) || (createNew && !title.trim())) {toast.error('Choose a case or enter a new case name.');return;}
    if (!files.length) return;
    setBusy(true); let caseId=selectedCase;
    try {
      if (createNew) {setStage('Creating case…'); const created=await createCase.mutateAsync({title:title.trim(),description,priority:'medium'}); caseId=created.id;setSelectedCase(caseId);setCreateNew(false);}
      let lastId=''; let failures=0;
      for (let i=0;i<files.length;i++) {
        setStage(`Saving file ${i+1} of ${files.length}…`);
        const media=await uploadMedia.mutateAsync({file:files[i],caseId}); lastId=media.id;
        if (enabled) {setStage(`Screening file ${i+1} of ${files.length}…`);try {await startAnalysis.mutateAsync({mediaId:media.id});}catch{failures++;}}
      }
      toast.success(failures ? 'Files saved. Some screenings were unavailable; review the case for details.' : enabled ? 'Files saved and screening completed.' : 'Files saved to your case. Screening was not performed.');
      navigate(enabled && files.length===1 && !failures ? `/analysis/${lastId}` : `/cases/${caseId}`);
    } catch(e) {toast.error(e instanceof Error?e.message:'Could not save files.');if(caseId) navigate(`/cases/${caseId}`);} finally {setBusy(false);}
  };
  return <><Header title="Media evidence" subtitle="Keep your evidence organized. Understand what the tools can—and cannot—tell you."/><div className="page-shell max-w-5xl space-y-6">
    <QuickImageCheck/>
    <VideoCheck/>
    <div className="space-y-2"><h2 className="text-xl font-semibold">Save evidence to a case</h2>
      <p role="status" className="text-sm text-muted-foreground">{capabilities.error?.message || capabilities.data?.message}</p>
      <Link className="inline-flex items-center gap-2 text-sm font-medium text-primary" to="/verify-claim">Check a claim about this media <ArrowRight size={15}/></Link>
    </div>
    <div className="grid items-start gap-6 lg:grid-cols-[1fr_1.3fr]"><section className="forensic-card p-6"><span className="eyebrow">01 / ORGANIZE</span><h3 className="mb-5 mt-2 text-lg font-semibold">Choose a case</h3>{!createNew ? <div className="space-y-4"><Label htmlFor="case-select">Existing case</Label><Select value={selectedCase} onValueChange={setSelectedCase} disabled={busy}><SelectTrigger id="case-select"><SelectValue placeholder="Select a case"/></SelectTrigger><SelectContent>{cases.map(c=><SelectItem key={c.id} value={c.id}>{c.title}</SelectItem>)}</SelectContent></Select><Button variant="outline" disabled={busy} className="w-full" onClick={()=>setCreateNew(true)}><Plus size={16} className="mr-2"/>Create a new case</Button></div> : <div className="space-y-4"><div><Label htmlFor="case-title">Case name</Label><Input id="case-title" value={title} onChange={e=>setTitle(e.target.value)} disabled={busy} placeholder="e.g. Viral video review" className="mt-2"/></div><div><Label htmlFor="case-description">Description (optional)</Label><Textarea id="case-description" value={description} onChange={e=>setDescription(e.target.value)} disabled={busy} className="mt-2"/></div><Button variant="ghost" disabled={busy} onClick={()=>setCreateNew(false)}>Use an existing case</Button></div>}</section>
    <section className="forensic-card p-6"><span className="eyebrow">02 / ADD EVIDENCE</span><h3 className="mb-5 mt-2 text-lg font-semibold">Select your files</h3><MediaUploader onUpload={setFiles} disabled={busy}/><Button size="lg" className="mt-6 w-full" onClick={submit} disabled={busy||!files.length||capabilities.isLoading}>{busy?<><Loader2 size={17} className="mr-2 animate-spin"/>{stage}</>:enabled?'Save & run experimental screening':'Save files to case'}<ArrowRight size={16} className="ml-2"/></Button><p className="mt-3 text-center text-xs text-muted-foreground">Saved files use your account's private storage.</p></section></div>
  </div></>;
}
