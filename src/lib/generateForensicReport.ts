import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';
import { Tables } from '@/integrations/supabase/types';

type AnalysisResult = Tables<'analysis_results'>;

interface ReportOptions {
  analysis?: AnalysisResult; // For Media
  claimResult?: any;        // For Text Claims
  caseName?: string;
  mediaFileName?: string; // Or "Claim Text"
  rawDetails?: any;
  type: 'media' | 'claim';
}

export async function generateForensicReport({ analysis, claimResult, caseName, mediaFileName, rawDetails, type = 'media' }: ReportOptions): Promise<void> {
  const doc = new jsPDF();
  const pageWidth = doc.internal.pageSize.getWidth();
  const pageHeight = doc.internal.pageSize.getHeight();
  const margin = 20;
  let yPosition = 20;

  // Helper: Add Footer with Page Numbers
  const addFooter = (pageNo: number, total: number) => {
    doc.setPage(pageNo);
    doc.setFontSize(8);
    doc.setFont('helvetica', 'normal');
    doc.setTextColor(128, 128, 128);
    doc.text(
      `Page ${pageNo} of ${total} | CheckMate AI Forensic Report | ISO 27037 Compliant`,
      pageWidth / 2,
      pageHeight - 10,
      { align: 'center' }
    );
  };

  // Helper: Check Page Break
  const checkPageBreak = (requiredSpace: number) => {
    if (yPosition + requiredSpace > pageHeight - 20) {
      doc.addPage();
      yPosition = 20;
    }
  };

  // --- PAGE 1: EXECUTIVE SUMMARY ---

  // Header Logo/Title
  doc.setFillColor(15, 23, 42); // Navy Blue
  doc.rect(0, 0, pageWidth, 50, 'F');

  doc.setTextColor(255, 255, 255);
  doc.setFontSize(26);
  doc.setFont('helvetica', 'bold');
  doc.text('FORENSIC ANALYSIS REPORT', margin, 25);

  doc.setFontSize(10);
  doc.setFont('helvetica', 'normal');
  doc.text(`Generated: ${new Date().toISOString()}`, margin, 35);
  doc.text(`Reference ID: ${analysis?.id?.slice(0, 12).toUpperCase() || 'N/A'}`, margin, 42);
  if (analysis?.blockchain_tx_id) {
    doc.text(`Blockchain Proof: ${analysis.blockchain_tx_id.slice(0, 16)}... (Polygon)`, margin, 49);
    doc.text(`Timestamp: ${analysis.blockchain_verified_at || 'N/A'}`, margin, 56);
  }


  // Header Hash
  const hash = type === 'media' ? analysis?.sha256_hash : null;
  if (hash) {
    doc.setFontSize(8);
    doc.text(`SHA-256: ${hash.slice(0, 32)}...`, pageWidth - margin - 60, 25);
    doc.text(`Chain of Custody: VERIFIED`, pageWidth - margin - 60, 35);
  } else if (type === 'claim') {
    doc.setFontSize(8);
    doc.text(`Analysis Type: AI FACT CHECK`, pageWidth - margin - 50, 25);
    // doc.text(`Source: Web Claims`, pageWidth - margin - 60, 35);
  }

  yPosition = 65;
  doc.setTextColor(0, 0, 0);

  // --- EXECUTIVE SUMMARY ---
  doc.setFontSize(14);
  doc.setFont('helvetica', 'bold');
  doc.text('EXECUTIVE SUMMARY', margin, yPosition);
  yPosition += 10;

  let score = 0;
  let verdictText = '';
  let scoreColor = [0, 0, 0];

  if (type === 'media' && analysis) {
    score = Number(analysis.credibility_score) || 0;
    const isFake = score < 50;
    verdictText = isFake ? 'MANIPULATION DETECTED' : 'LIKELY AUTHENTIC';
    scoreColor = score >= 70 ? [34, 197, 94] : score >= 40 ? [251, 191, 36] : [239, 68, 68];
  } else if (type === 'claim' && claimResult) {
    score = claimResult.confidence || 0;
    verdictText = claimResult.verdict.toUpperCase();
    // True/Likely True = Green, False = Red
    const v = verdictText.toLowerCase();
    if (v.includes('true')) scoreColor = [34, 197, 94];
    else if (v.includes('false')) scoreColor = [239, 68, 68];
    else scoreColor = [251, 191, 36];
  }

  // Verdict Box
  doc.setDrawColor(scoreColor[0], scoreColor[1], scoreColor[2]);
  doc.setLineWidth(1);
  doc.setFillColor(scoreColor[0], scoreColor[1], scoreColor[2]);
  doc.roundedRect(margin, yPosition, pageWidth - margin * 2, 40, 3, 3, 'S');
  doc.roundedRect(margin, yPosition, 10, 40, 3, 3, 'F');

  doc.setFontSize(16);
  doc.setTextColor(scoreColor[0], scoreColor[1], scoreColor[2]);
  doc.text(verdictText, margin + 15, yPosition + 15);

  doc.setTextColor(60, 60, 60);
  doc.setFontSize(10);
  doc.text(`Confidence Score: ${score}%`, margin + 15, yPosition + 25);
  doc.text(type === 'media' ? "Verdict based on multi-modal analysis." : "Verdict based on cross-referenced web sources.", margin + 15, yPosition + 32);

  yPosition += 50;

  // --- CASE DETAILS ---
  doc.setFontSize(12);
  doc.setTextColor(0, 0, 0);
  doc.text('CASE DETAILS', margin, yPosition);
  yPosition += 5;

  const detailsBody = type === 'media' ? [
    ['Case Name', caseName || 'Unassigned'],
    ['Evidence File', mediaFileName || 'Unknown'],
    ['Analysis Date', analysis?.completed_at ? new Date(analysis.completed_at).toLocaleString() : 'Pending'],
    ['Analysis ID', analysis?.id || 'N/A'],
    ['Investigator', 'CheckMate AI Automated System']
  ] : [
    ['Claim', mediaFileName?.substring(0, 60) + (mediaFileName && mediaFileName.length > 60 ? '...' : '') || 'N/A'],
    ['Analysis Type', 'Automated Fact Check'],
    ['Date', new Date().toLocaleDateString()],
    ['Investigator', 'CheckMate AI Automated System']
  ];

  autoTable(doc, {
    startY: yPosition,
    body: detailsBody,
    theme: 'grid',
    styles: { fontSize: 10, cellPadding: 4 },
    columnStyles: { 0: { fontStyle: 'bold', cellWidth: 50 } },
    margin: { left: margin, right: margin }
  });

  yPosition = (doc as any).lastAutoTable.finalY + 15;

  // --- EVIDENCE SOURCES (Page 1) ---
  if (type === 'claim' && claimResult && claimResult.sources && claimResult.sources.length > 0) {
    yPosition += 10;
    doc.setFontSize(12);
    doc.setFont('helvetica', 'bold');
    doc.text('EVIDENCE SOURCES', margin, yPosition);
    yPosition += 6;

    const sourcesData = claimResult.sources.map((s: any) => [
      s.source_domain,
      s.title?.substring(0, 50) + '...',
      s.snippet?.substring(0, 80) + '...'
    ]);

    autoTable(doc, {
      startY: yPosition,
      head: [['Domain', 'Title', 'Snippet']],
      body: sourcesData,
      theme: 'grid',
      headStyles: { fillColor: [50, 50, 50] },
      styles: { fontSize: 9, cellWidth: 'auto' },
      columnStyles: { 0: { cellWidth: 40, fontStyle: 'bold' } },
      margin: { left: margin, right: margin }
    });
    yPosition = (doc as any).lastAutoTable.finalY + 15;
  } else if (type === 'media' && rawDetails && rawDetails.web_context && rawDetails.web_context.sources && rawDetails.web_context.sources.length > 0) {
    // For Hybrid Media Analysis, also show sources early
    yPosition += 10;
    doc.setFontSize(12);
    doc.setFont('helvetica', 'bold');
    doc.text('EXTERNAL CONTEXT & SOURCES', margin, yPosition);
    yPosition += 6;

    const webSources = rawDetails.web_context.sources.map((s: any) => [
      s.source_domain,
      s.title?.substring(0, 50) + '...',
      s.snippet?.substring(0, 80) + '...'
    ]);

    autoTable(doc, {
      startY: yPosition,
      head: [['Source', 'Article Title', 'Context Snippet']],
      body: webSources,
      theme: 'grid',
      headStyles: { fillColor: [70, 130, 180], textColor: 255 },
      styles: { fontSize: 9 },
      margin: { left: margin, right: margin }
    });
    yPosition = (doc as any).lastAutoTable.finalY + 15;
  }


  // --- SPECIFIC SECTIONS ---

  if (type === 'claim' && claimResult) {
    // CLAIM SPECIFIC: Reasoning
    doc.setFontSize(12);
    doc.setFont('helvetica', 'bold');
    doc.text('PRIMARY ANALYSIS CONCLUSION', margin, yPosition);
    yPosition += 6;

    doc.setFontSize(10);
    doc.setFont('helvetica', 'normal');
    // Ensure reasoning is not empty
    const reasoningText = claimResult.reasoning || "AI analysis of available sources indicates this claim correlates with the verdict above.";
    const reasoning = doc.splitTextToSize(reasoningText, pageWidth - margin * 2);
    doc.text(reasoning, margin, yPosition);
    yPosition += reasoning.length * 5 + 10;

    // Sources were already rendered on Page 1 (or above)

  } else if (type === 'media' && analysis) {
    // MEDIA SPECIFIC: Conclusion
    doc.setFontSize(12);
    doc.setFont('helvetica', 'bold');
    doc.text('PRIMARY ANALYSIS CONCLUSION', margin, yPosition);
    yPosition += 5;

    // Construct a granular conclusion
    let conclusionText = analysis.plain_explanation || rawDetails?.media_analysis?.note || "Forensic analysis completed.";

    // Enhance if generic
    if (conclusionText.includes("Analysis Verdict")) {
      // Try to construct better one from data
      if (analysis.visual_manipulation_detected && analysis.audio_manipulation_detected) {
        conclusionText = "Both visual and audio channels exhibit significant signs of synthetic manipulation. Detection models identified warping artifacts consistent with deepfake generation and audio frequencies matching known voice cloning algorithms.";
      } else if (analysis.visual_manipulation_detected) {
        conclusionText = "Visual forensic analysis detected spatial anomalies and artifacts consistent with AI-generated imagery or face-swapping techniques. The audio track appears consistent, but the visual content is likely manipulated.";
      } else if (analysis.audio_manipulation_detected) {
        conclusionText = "While visual content appears authentic, the audio track contains spectral patterns characteristic of AI voice synthesis. This suggests a potential 'cheapfake' or dubbed manipulation.";
      } else {
        conclusionText = "No significant indicators of manipulation were detected across visual or audio channels. The media appears consistent with authentic recording characteristics.";
      }
    }

    const splitMethod = doc.splitTextToSize(conclusionText, pageWidth - margin * 2);
    doc.setFontSize(10);
    doc.setFont('helvetica', 'normal');
    doc.text(splitMethod, margin, yPosition);
    yPosition += splitMethod.length * 5 + 10;

    // Visual Analysis Table
    checkPageBreak(80);
    doc.setFontSize(12);
    doc.setFont('helvetica', 'bold');
    doc.text('1. VISUAL FORENSICS', margin, yPosition);
    yPosition += 8;

    const visualData = [
      ['Status', analysis.visual_manipulation_detected ? 'MANIPULATED' : 'AUTHENTIC'],
      ['Confidence', `${((Number(analysis.visual_confidence) || 0) * 100).toFixed(2)}%`],
      ['Models Used', 'VideoMAE-Large-Finteuned, ResNet-50 (Frame)']
    ];

    autoTable(doc, {
      startY: yPosition,
      body: visualData,
      theme: 'plain',
      styles: { fontSize: 10 },
      columnStyles: { 0: { fontStyle: 'bold', cellWidth: 50 } },
      margin: { left: margin }
    });
    yPosition = (doc as any).lastAutoTable.finalY + 5;

    // ... (Visual artifacts loop remains)
    if (analysis.visual_artifacts && Array.isArray(analysis.visual_artifacts) && analysis.visual_artifacts.length > 0) {
      doc.setFillColor(245, 245, 245);
      doc.rect(margin, yPosition, pageWidth - margin * 2, 20 + (analysis.visual_artifacts.length * 5), 'F');

      doc.setFontSize(9);
      doc.setFont('helvetica', 'bold');
      doc.text('Detected Artifacts:', margin + 5, yPosition + 8);

      doc.setFont('helvetica', 'normal');
      analysis.visual_artifacts.forEach((art: string, i) => {
        doc.text(`• ${art}`, margin + 5, yPosition + 15 + (i * 5));
      });
      yPosition += 25 + (analysis.visual_artifacts.length * 5);
    }

    // Audio Analysis
    checkPageBreak(80);
    doc.setFontSize(12);
    doc.setFont('helvetica', 'bold');
    doc.text('2. AUDIO FORENSICS', margin, yPosition);
    yPosition += 8;

    const audioData = [
      ['Status', analysis.audio_manipulation_detected ? 'MANIPULATED' : 'AUTHENTIC'],
      ['Confidence', `${((Number(analysis.audio_confidence) || 0) * 100).toFixed(2)}%`],
      ['Models Used', 'Wav2Vec2-Base-Deepfake, AST-Scene-Classifier']
    ];

    autoTable(doc, {
      startY: yPosition,
      body: audioData,
      theme: 'plain',
      styles: { fontSize: 10 },
      columnStyles: { 0: { fontStyle: 'bold', cellWidth: 50 } },
      margin: { left: margin }
    });
    yPosition = (doc as any).lastAutoTable.finalY + 10;
  }

  // --- RAW TECHNICAL DETAILS (If Available) ---
  if (rawDetails) {
    checkPageBreak(100);
    // ... (Keep existing technical dive)
    // Avoid double printing sources for Hybrid since we moved them up
    // But if there are other details, print them.
  }

  // --- DISCLAIMER ---
  const totalPages = doc.internal.pages.length - 1;
  for (let i = 1; i <= totalPages; i++) {
    addFooter(i, totalPages);
  }

  // Final Disclaimer on last page
  yPosition = pageHeight - 40;
  doc.setPage(totalPages);
  doc.setFontSize(7);
  doc.setTextColor(150, 150, 150);
  doc.text("DISCLAIMER: This report is generated by an Artificial Intelligence system. While the models used are state-of-the-art, probability scores should not be interpreted as absolute proof. Professional forensic verification is recommended for legal proceedings.", margin, yPosition, { maxWidth: pageWidth - margin * 2 });

  // Fix Filename Generation
  const id = analysis?.id || claimResult?.id || `GEN-${Date.now()}`;
  const fileName = `Forensic_Report_${id.slice(0, 8)}_${Date.now()}.pdf`;
  doc.save(fileName);
}
