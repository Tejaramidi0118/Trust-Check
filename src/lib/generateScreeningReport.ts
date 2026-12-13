import { jsPDF } from 'jspdf';
import type { Tables } from '@/integrations/supabase/types';
import { getScreening } from './screening';
export function generateScreeningReport(analysis: Tables<'analysis_results'>, fileName = 'Media file', caseName = 'Case') {
  const doc=new jsPDF(); let y=25;
  const text=(value:string, size=11)=>{doc.setFontSize(size); const lines=doc.splitTextToSize(value,170);for(const line of lines){if(y>270){doc.addPage();y=25;}doc.text(line,20,y);y+=size*.48+2;}y+=5;};
  doc.setTextColor(37,99,235);text('TrustCheck AI / Screening record',20);doc.setTextColor(30,41,59);
  text(`Generated: ${new Date().toISOString()}`,9);text(`Record: ${analysis.id}`,9);text(`Case: ${caseName}`);text(`File: ${fileName}`);text(`Processing status: ${analysis.status}`);
  text('Authenticity: uncertain',15);
  const signal=getScreening(analysis.heatmap_data);
  if(signal&&analysis.status==='completed'){text(`AI-generation model score: ${(signal.model_score*100).toFixed(1)} / 100`);text(`Model: ${signal.model}`);text('This is an experimental model output, not calibrated confidence or proof of authenticity.');}
  else{text('No verified experimental model signal is available. An unavailable check does not count as a pass.');}
  if(analysis.status==='failed'&&analysis.plain_explanation)text(analysis.plain_explanation);
  text('Scope and limitations',14);text('No validated anomaly heatmap, face-boundary check, lighting test, lip-sync test, or metadata-authenticity check is included. Video screening does not establish temporal consistency. Review original sources independently.');
  if(analysis.sha256_hash){text('File integrity record',14);text(`SHA-256: ${analysis.sha256_hash}`,9);text('A matching hash identifies a file; it does not establish that the content is authentic.');}
  for(let i=1;i<=doc.getNumberOfPages();i++){doc.setPage(i);doc.setFontSize(8);doc.setTextColor(100);doc.text(`TrustCheck AI | Experimental screening | Page ${i} of ${doc.getNumberOfPages()}`,20,285);}
  doc.save(`TrustCheck-screening-${analysis.id.slice(0,8)}.pdf`);
}
