import { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';

export function SessionLoading() {
  const [slowConnection, setSlowConnection] = useState(false);
  useEffect(() => {
    setSlowConnection(false);
    const timeout = window.setTimeout(() => setSlowConnection(true), 15000);
    return () => window.clearTimeout(timeout);
  }, []);

  return (
      <div className="min-h-screen flex flex-col items-center justify-center gap-4 bg-background p-6 text-center" role="status">
        <Loader2 className="h-8 w-8 animate-spin text-primary" aria-hidden="true" />
        <p className="font-medium">{slowConnection ? 'Connecting is taking longer than expected' : 'Connecting to your workspace…'}</p>
        {slowConnection && <><p className="max-w-md text-sm text-muted-foreground">We’re still checking your session. Check your connection and whether the Supabase project is active, then retry.</p><Button variant="outline" onClick={() => window.location.reload()}>Retry connection</Button></>}
      </div>
    );
}
