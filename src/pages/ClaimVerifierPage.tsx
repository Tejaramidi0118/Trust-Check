import { useAuth } from '@/contexts/AuthContext';

import { useLocation } from 'react-router-dom';
import { useState } from 'react';
import { Header } from '@/components/layout/Header';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Search, Globe, CheckCircle, AlertTriangle, XCircle, ExternalLink, Loader2, Info, Download } from 'lucide-react';
import { toast } from 'sonner';

interface VerificationResult {
    verdict: string;
    query?: string;
    evidence_counts?: { found?: number; analyzed?: number };
    providers?: Array<{ provider: string; status: string; message: string }>;
    answer?: { text: string; citations: Array<{ source_id: number; title: string; url: string }> };
    reasoning: string;
    sources: Array<{
        title: string;
        url: string;
        snippet: string;
        source_domain: string;
        published_at?: string;
        verdict?: string;
        reason?: string;
        quote?: string;
        coverage?: string;
    }>;
    metadata?: {
        extraction: {
            event: string;
            location: string | null;
            date: string | null;
        }
    }
}

export default function ClaimVerifierPage() {
    const { session } = useAuth();
    const suggested = useLocation().state?.claim;
    const [claim, setClaim] = useState<string>(typeof suggested === 'string' ? suggested.slice(0, 2000) : '');
    const [isVerifying, setIsVerifying] = useState(false);
    const [result, setResult] = useState<VerificationResult | null>(null);

    const handleVerify = async () => {
        if (!claim.trim()) return;

        setIsVerifying(true);
        setResult(null);

        const formData = new FormData();
        formData.append('text', claim);

        try {
            if (!session) throw new Error('Sign in or continue as a guest to check a claim.');
            const response = await fetch(import.meta.env.MODE === 'vercel' ? '/api/claim' : '/verify/claim', {
                method: 'POST',
                headers: { Authorization: 'Bearer ' + session.access_token },
                signal: AbortSignal.timeout(90000),
                body: formData,
            });

            if (!response.ok) {
                const problem = await response.json().catch(() => null);
                throw new Error(typeof problem?.detail === 'string' ? problem.detail : 'Verification failed. Please retry.');
            }

            const data = await response.json();
            setResult(data);
            toast.success('Claim verification complete');
        } catch (err) {
            toast.error(err instanceof Error ? err.message : 'Verification failed. Please retry.');
        } finally {
            setIsVerifying(false);
        }
    };

    const getVerdictColor = (verdict: string) => {
        switch (verdict.toLowerCase()) {
            case 'evidence supports':
            case 'true':
            case 'likely true':
            case 'possibly true':
                return 'text-trust bg-trust/10 border-trust/20';
            case 'evidence contradicts':
            case 'false':
            case 'likely false':
            case 'false claim':
                return 'text-danger bg-danger/10 border-danger/20';
            default:
                return 'text-warning bg-warning/10 border-warning/20';
        }
    };

    const getVerdictIcon = (verdict: string) => {
        switch (verdict.toLowerCase()) {
            case 'evidence supports':
            case 'true':
            case 'likely true':
            case 'possibly true':
                return CheckCircle;
            case 'evidence contradicts':
            case 'false':
            case 'likely false':
                return XCircle;
            default:
                return AlertTriangle;
        }
    };

    const Icon = result ? getVerdictIcon(result.verdict) : AlertTriangle;

    return (
        <div className="min-h-screen bg-background">
            <Header title="Claim verifier" subtitle="Find the sources. Read the context. Make an informed judgment." />

            <main className="page-shell max-w-5xl space-y-8">

                <div className="space-y-3"><span className="eyebrow">START WITH A QUESTION</span><h2 className="text-3xl font-semibold sm:text-4xl">What would you like to <span className="text-primary">check?</span></h2><p className="max-w-2xl text-sm leading-7 text-muted-foreground">Describe a specific claim, including dates and locations when possible. We’ll look for published evidence and link you to the sources.</p></div>
                {/* Input Section */}
                <section className="space-y-4">
                    <div className="forensic-card p-6 space-y-4">
                        <h2 className="text-lg font-semibold flex items-center gap-2">
                            <Search className="w-5 h-5 text-primary" />
                            Your claim
                        </h2>
                        <Textarea
                            aria-label="Claim to verify"
                            placeholder="Enter a claim to verify (e.g., 'This video shows an earthquake in Nepal')"
                            className="resize-none min-h-40 text-base bg-white leading-7"
                            maxLength={2000}
                            value={claim}
                            onChange={(e) => {setResult(null); setClaim(e.target.value);}}
                        />
                        <div className="flex justify-end">
                            <Button
                                size="lg"
                                onClick={handleVerify}
                                disabled={isVerifying || !claim.trim()}
                                className="w-full md:w-auto"
                            >
                                {isVerifying ? (
                                    <>
                                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                                        Searching and assessing sources…
                                    </>
                                ) : (
                                    <>
                                        <Globe className="mr-2 h-4 w-4" />
                                        Verify Claim
                                    </>
                                )}
                            </Button>
                        </div>
                    </div>
                </section>

                {/* Results Section */}
                {result && (
                    <section className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">

                        {/* Verdict Card */}
                        <div className={`forensic-card p-8 border-2 ${getVerdictColor(result.verdict)}`}>
                            <div className="flex flex-col md:flex-row items-center justify-between gap-6">
                                <div className="flex items-center gap-4">
                                    <Icon className="w-16 h-16" />
                                    <div>
                                        <h1 className="text-3xl font-bold uppercase tracking-tight">{result.verdict}</h1>
                                        <p className="text-muted-foreground mt-1 text-lg">{result.reasoning}</p>
                                    </div>
                                </div>

                                <div className="w-full md:w-64 space-y-2">
                                    <p className="text-sm text-muted-foreground">
                                        {result.evidence_counts?.found ?? 0} {result.evidence_counts?.found === 1 ? "source" : "sources"} found · {result.evidence_counts?.analyzed ?? 0} assessed
                                    </p>
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        className="w-full mt-2"
                                        onClick={async () => {
                                            const { generateForensicReport } = await import('@/lib/generateForensicReport');
                                            await generateForensicReport({
                                                claimResult: result,
                                                mediaFileName: claim,
                                                type: 'claim'
                                            });
                                            toast.success('Fact-Check Report Downloaded');
                                        }}
                                    >
                                        <Download className="mr-2 h-4 w-4" /> Download Report
                                    </Button>
                                </div>
                            </div>

                            {/* Extraction Metadata */}
                            {result.metadata?.extraction && (
                                <div className="mt-6 pt-6 border-t border-border/50 grid grid-cols-3 gap-4 text-sm">
                                    <div>
                                        <span className="text-muted-foreground block text-xs uppercase tracking-wider mb-1">Event Detected</span>
                                        <span className="font-medium bg-background px-2 py-1 rounded border">{result.metadata.extraction.event || 'N/A'}</span>
                                    </div>
                                    <div>
                                        <span className="text-muted-foreground block text-xs uppercase tracking-wider mb-1">Location</span>
                                        <span className="font-medium bg-background px-2 py-1 rounded border">{result.metadata.extraction.location || 'Unknown'}</span>
                                    </div>
                                    <div>
                                        <span className="text-muted-foreground block text-xs uppercase tracking-wider mb-1">Date Context</span>
                                        <span className="font-medium bg-background px-2 py-1 rounded border">{result.metadata.extraction.date || 'Unknown'}</span>
                                    </div>
                                </div>
                            )}
                        </div>

                        {result.answer && (
                            <Card className="border-primary/30 break-words">
                                <CardHeader><CardTitle>Evidence-based answer</CardTitle></CardHeader>
                                <CardContent className="space-y-3">
                                    <p className="whitespace-pre-wrap">{result.answer.text}</p>
                                    <div className="flex flex-wrap gap-3">
                                        {result.answer.citations.map(citation => (
                                            <a key={citation.source_id} href={citation.url} target="_blank" rel="noopener noreferrer" className="text-primary underline text-sm">
                                                [{citation.source_id}] {citation.title}
                                            </a>
                                        ))}
                                    </div>
                                </CardContent>
                            </Card>
                        )}
                        {result.query && <p className="text-sm text-muted-foreground">Search query: {result.query}</p>}
                        {result.providers?.map((notice, index) => (
                            <p role="status" key={index} className={notice.status === 'ok' ? 'text-sm text-slate-600' : 'text-sm text-amber-800'}>{notice.provider}: {notice.message}</p>
                        ))}

                        {/* Evidence List */}
                        <div className="grid gap-4">
                            <h3 className="text-xl font-semibold flex items-center gap-2">
                                <Info className="w-5 h-5" />
                                Evidence Sources
                            </h3>

                            {result.sources.length === 0 ? (
                                <div className="p-8 text-center border rounded-lg bg-muted/20 text-muted-foreground">
                                    No matching public sources found for this claim.
                                </div>
                            ) : (
                                result.sources.map((source, idx) => (
                                    <Card key={idx} className="hover:bg-muted/50 transition-colors border-l-4 border-l-primary/20">
                                        <CardHeader className="pb-2">
                                            <div className="flex justify-between items-start">
                                                <div className="space-y-1">
                                                    <CardTitle className="text-base font-medium text-primary">
                                                        <a href={source.url} target="_blank" rel="noopener noreferrer" className="hover:underline flex items-center gap-1">
                                                            {source.title}
                                                            <ExternalLink className="h-3 w-3" />
                                                        </a>
                                                    </CardTitle>
                                                    <CardDescription className="text-xs font-mono">
                                                        {source.source_domain?.toUpperCase()} {source.published_at ? `• Published ${source.published_at}` : "• Publication date unavailable"}
                                                    </CardDescription>
                                                </div>
                                            </div>
                                        </CardHeader>
                                        <CardContent>
                                            <Badge variant="outline" className="mb-2">{source.verdict?.replace(/_/g, ' ') || 'not assessed'}</Badge>
                                            {source.coverage && <p className="mb-2 text-xs font-medium text-blue-800">{source.coverage}</p>}
                                            {source.quote && <blockquote className="border-l-2 pl-3 mb-3 text-sm">{source.quote}</blockquote>}
                                            {source.reason && <p className="text-sm mb-2">{source.reason}</p>}
                                            <p className="text-sm text-foreground/80 line-clamp-3">
                                                "{source.snippet}"
                                            </p>
                                        </CardContent>
                                    </Card>
                                ))
                            )}
                        </div>

                    </section>
                )}
            </main>
        </div>
    );
}

