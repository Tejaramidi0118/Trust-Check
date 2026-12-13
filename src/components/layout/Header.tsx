import { LogOut } from 'lucide-react';
import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/contexts/AuthContext';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { AlertDialog, AlertDialogContent, AlertDialogHeader, AlertDialogTitle, AlertDialogDescription, AlertDialogFooter, AlertDialogCancel } from '@/components/ui/alert-dialog';

export function Header({ title, subtitle }: { title: string; subtitle?: string }) {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [confirmExit, setConfirmExit] = useState(false);
  const [leaving, setLeaving] = useState(false);
  const guest = !!user?.is_anonymous;
  const leave = async () => {
    setLeaving(true);
    try {
      await signOut();
      navigate('/auth');
    } catch {
      toast.error('Could not sign out. Please try again.');
    } finally {
      setLeaving(false);
    }
  };
  return <>
    <header className="flex min-h-20 items-center justify-between gap-4 border-b bg-white/90 px-5 py-4 sm:px-8">
      <div className="min-w-0"><p className="mb-1 text-[10px] font-medium uppercase tracking-[.15em] text-muted-foreground">Your workspace /</p><h1 className="text-xl font-semibold">{title}</h1>{subtitle && <p className="mt-1 text-xs text-muted-foreground sm:text-sm">{subtitle}</p>}</div>
      <div className="flex shrink-0 items-center gap-3">
        {guest ? <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-primary">Guest</span> : <span className="hidden h-9 w-9 items-center justify-center rounded-full bg-blue-50 text-sm font-semibold text-primary sm:flex">{user?.email?.[0]?.toUpperCase() || 'T'}</span>}
        <Button variant="ghost" size="icon" disabled={leaving} aria-label={guest ? 'Leave guest session' : 'Sign out'} onClick={() => guest ? setConfirmExit(true) : void leave()}><LogOut size={17}/></Button>
      </div>
    </header>
    <AlertDialog open={confirmExit} onOpenChange={setConfirmExit}>
      <AlertDialogContent>
        <AlertDialogHeader><AlertDialogTitle>Leave your guest workspace?</AlertDialogTitle><AlertDialogDescription>You won't be able to reopen this guest workspace after signing out. Saved files are not deleted or transferred to a new account. Download any reports you want to keep before leaving.</AlertDialogDescription></AlertDialogHeader>
        <AlertDialogFooter><AlertDialogCancel disabled={leaving}>Stay here</AlertDialogCancel><Button disabled={leaving} onClick={leave}>{leaving ? 'Leaving…' : 'Leave guest session'}</Button></AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  </>;
}
