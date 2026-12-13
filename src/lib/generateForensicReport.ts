import { jsPDF } from 'jspdf';
import type { Tables } from '@/integrations/supabase/types';
import { generateScreeningReport } from './generateScreeningReport';
interface ClaimReport {
  verdict: string; reasoning?: string; query?: string;
  evidence_counts?: {found?:number; analyzed?:number};
  answer?: {text:string; citations?:Array<{source_id:number;title:string;url:string}>};
  sources?:Array<{title:string;url:string;snippet?:string;quote?:string;reason?:string;verdict?:string;published_at?:string}>;
}
interface ReportOptions {analysis?: Tables<'analysis_results'>; claimResult?:ClaimReport; caseName?:string; mediaFileName?:string; rawDetails?:unknown; type:'media'|'claim'}
export async function generateForensicReport({analysis,claimResult,caseName,mediaFileName,type}:ReportOptions):Promise<void> {
  if(type==='media'){if(!analysis)throw new Error('A screening record is required.');generateScreeningReport(analysis,mediaFileName,caseName);return;}
  if(!claimResult)throw new Error('A claim result is required.');
  const doc=new jsPDF();let y=25;
  const text=(value:string,size=11)=>{doc.setFontSize(size);for(const line of doc.splitTextToSize(value,170)){if(y>270){doc.addPage();y=25;}doc.text(line,20,y);y+=size*.48+2;}y+=5;};
  doc.setTextColor(37,99,235);text('TrustCheck AI / Evidence review',20);doc.setTextColor(30,41,59);
  text(`Generated: ${new Date().toISOString()}`,9);text(`Claim: ${mediaFileName||claimResult.query||'Not recorded'}`);text(claimResult.verdict,15);
  text(`${claimResult.evidence_counts?.found??claimResult.sources?.length??0} sources found; ${claimResult.evidence_counts?.analyzed??0} assessed.`);
  if(claimResult.reasoning)text(claimResult.reasoning);
  if(claimResult.answer?.text){text('Evidence-based answer',14);text(claimResult.answer.text);for(const c of claimResult.answer.citations||[])text(`[${c.source_id}] ${c.title}: ${c.url}`,9);}
  text('Sources for independent review',14);
  for(const [i,source] of (claimResult.sources||[]).entries()){text(`${i+1}. ${source.title}`,12);text(source.url,9);if(source.published_at)text(`Published: ${source.published_at}`,9);if(source.verdict)text(`Assessment: ${source.verdict}`);if(source.reason)text(source.reason);if(source.quote)text(`Quoted evidence: ${source.quote}`);else if(source.snippet)text(source.snippet);}
  text('This report summarizes retrieved evidence and an AI assessment. Sources can be incomplete or outdated. Open the original links and cross-check independently.',10);
  for(let i=1;i<=doc.getNumberOfPages();i++){doc.setPage(i);doc.setFontSize(8);doc.setTextColor(100);doc.text(`TrustCheck AI | Evidence review | Page ${i} of ${doc.getNumberOfPages()}`,20,285);}
  doc.save(`TrustCheck-claim-${Date.now()}.pdf`);
}
