import { useState } from 'react';
import { Header } from '@/components/layout/Header';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Textarea } from '@/components/ui/textarea';
import { Loader2, CheckCircle, AlertTriangle, XCircle, Search, FileText, ExternalLink } from 'lucide-react';
import { toast } from 'sonner';
import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';

interface Source {
    title: string;
    url: string;
    source: string;
    timestamp: string;
    snippet: string;
}

interface VerificationResult {
    verdict: string;
    truth_score: number;
    confidence: number;
    reasoning: string;
    sources: Source[];
    metadata: {
        Event: string;
        Location: string;
        Date: string;
    };
}

export default function ClaimVerificationPage() {
    const [claim, setClaim] = useState('');
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<VerificationResult | null>(null);

    const handleVerify = async () => {
        if (!claim.trim()) return;
        setLoading(true);
        setResult(null);

        try {
            const response = await fetch('http://localhost:8000/verify/claim', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: claim }),
            });

            if (!response.ok) throw new Error('Verification failed');

            const data = await response.json();
            setResult(data);
        } catch (error) {
            toast.error("Failed to verify claim. Ensure backend is running.");
            console.error(error);
        } finally {
            setLoading(false);
        }
    };

    const getVerdictColor = (verdict: string) => {
        switch (verdict.toLowerCase()) {
            case 'likely true': return 'bg-green-500 hover:bg-green-600';
            case 'possibly true': return 'bg-yellow-500 hover:bg-yellow-600';
            case 'false': return 'bg-red-500 hover:bg-red-600';
            default: return 'bg-gray-500';
        }
    };

    const downloadReport = () => {
        if (!result) return;
        const doc = new jsPDF();

        doc.setFontSize(20);
        doc.text("TrustCheck AI - Claim Verification Report", 14, 20);

        doc.setFontSize(12);
        doc.text(`Claim: ${claim}`, 14, 30);
        doc.text(`Verdict: ${result.verdict}`, 14, 40);
        doc.text(`Truth Score: ${result.truth_score}/100`, 14, 50);
        doc.text(`Date: ${new Date().toLocaleDateString()}`, 14, 60);

        doc.text("Reasoning:", 14, 75);
        const splitReasoning = doc.splitTextToSize(result.reasoning, 180);
        doc.text(splitReasoning, 14, 85);

        const rows = result.sources.map(s => [s.source, s.title, s.timestamp?.substring(0, 10) || 'N/A']);

        autoTable(doc, {
            startY: 100,
            head: [['Source', 'Title', 'Date']],
            body: rows,
        });

        doc.save("claim_report.pdf");
    };

    return (
        <div className="min-h-screen bg-background">
            <Header title="Media Claim Verifier" subtitle="Cross-reference claims with reliable news sources" />

            <div className="container mx-auto p-6 max-w-4xl space-y-6">

                {/* Input Section */}
                <Card className="border-2 border-primary/10">
                    <CardHeader>
                        <CardTitle>Verify a Claim</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-4">
                        <Textarea
                            placeholder="e.g. 'Earthquake in Nepal Jan 2024' or paste a caption..."
                            value={claim}
                            onChange={(e) => setClaim(e.target.value)}
                            className="text-lg"
                            rows={3}
                        />
                        <Button onClick={handleVerify} disabled={loading} className="w-full" size="lg">
                            {loading ? <Loader2 className="mr-2 h-5 w-5 animate-spin" /> : <Search className="mr-2 h-5 w-5" />}
                            {loading ? 'Analyzing Sources...' : 'Verify Claim'}
                        </Button>
                    </CardContent>
                </Card>

                {/* Results Section */}
                {result && (
                    <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">

                        {/* Verdict Banner */}
                        <div className={`p-6 rounded-lg text-white shadow-lg flex items-center justify-between ${getVerdictColor(result.verdict)}`}>
                            <div className="flex items-center gap-4">
                                {result.verdict.includes('True') ? <CheckCircle className="h-10 w-10" /> : <XCircle className="h-10 w-10" />}
                                <div>
                                    <h2 className="text-3xl font-bold">{result.verdict}</h2>
                                    <p className="text-white/90 font-medium">Confidence: {result.confidence}% | Truth Score: {result.truth_score}/100</p>
                                </div>
                            </div>
                            <Button variant="secondary" onClick={downloadReport}>
                                <FileText className="mr-2 h-4 w-4" /> Download Report
                            </Button>
                        </div>

                        {/* Reasoning & Metadata */}
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                            <Card className="md:col-span-2">
                                <CardHeader><CardTitle>AI Reasoning</CardTitle></CardHeader>
                                <CardContent>
                                    <p className="text-muted-foreground leading-relaxed">{result.reasoning}</p>
                                </CardContent>
                            </Card>

                            <Card>
                                <CardHeader><CardTitle>Extracted Facts</CardTitle></CardHeader>
                                <CardContent className="space-y-2">
                                    <div className="flex justify-between border-b pb-2">
                                        <span className="text-muted-foreground">Event</span>
                                        <span className="font-semibold">{result.metadata.Event || 'N/A'}</span>
                                    </div>
                                    <div className="flex justify-between border-b pb-2">
                                        <span className="text-muted-foreground">Location</span>
                                        <span className="font-semibold">{result.metadata.Location || 'N/A'}</span>
                                    </div>
                                    <div className="flex justify-between pt-1">
                                        <span className="text-muted-foreground">Date</span>
                                        <span className="font-semibold">{result.metadata.Date || 'N/A'}</span>
                                    </div>
                                </CardContent>
                            </Card>
                        </div>

                        {/* Sources List */}
                        <Card>
                            <CardHeader className="flex flex-row items-center justify-between">
                                <CardTitle>Source Evidence ({result.sources.length})</CardTitle>
                                <Badge variant="outline">Powered by DuckDuckGo</Badge>
                            </CardHeader>
                            <CardContent>
                                <div className="space-y-4">
                                    {result.sources.map((source, idx) => (
                                        <div key={idx} className="flex flex-col p-4 border rounded-lg hover:bg-muted/50 transition-colors">
                                            <div className="flex justify-between items-start mb-2">
                                                <div className="space-y-1">
                                                    <h4 className="font-semibold text-primary hover:underline">
                                                        <a href={source.url} target="_blank" rel="noopener noreferrer">{source.title}</a>
                                                    </h4>
                                                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                                                        <Badge variant="secondary" className="text-xs">{source.source}</Badge>
                                                        <span>• {source.timestamp ? new Date(source.timestamp).toLocaleDateString() : 'Unknown Date'}</span>
                                                    </div>
                                                </div>
                                                <a href={source.url} target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-primary">
                                                    <ExternalLink className="h-4 w-4" />
                                                </a>
                                            </div>
                                            <p className="text-sm text-muted-foreground line-clamp-2">{source.snippet}</p>
                                        </div>
                                    ))}
                                </div>
                            </CardContent>
                        </Card>

                    </div>
                )}
            </div>
        </div>
    );
}
