import { ReactNode, useState } from 'react';
import { Sidebar } from './Sidebar';
import { Menu } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Sheet, SheetContent, SheetTitle, SheetDescription } from '@/components/ui/sheet';
import { cn } from '@/lib/utils';
import { useAuth } from '@/contexts/AuthContext';
export function AppLayout({ children }: {children: ReactNode}) {
  const { user } = useAuth();
  const [collapsed, setCollapsed] = useState(false);
  const [open, setOpen] = useState(false);
  return <div className="min-h-screen bg-background">
    <aside className={cn('fixed inset-y-0 left-0 z-40 hidden border-r lg:block', collapsed ? 'w-20' : 'w-64')}><Sidebar collapsed={collapsed} onToggle={() => setCollapsed(!collapsed)} /></aside>
    <div className="flex items-center gap-3 border-b bg-white px-4 py-3 lg:hidden"><Button variant="outline" size="icon" aria-label="Open navigation" onClick={() => setOpen(true)}><Menu size={20}/></Button><span className="font-bold">TrustCheck <span className="text-primary">AI</span></span></div>
    <Sheet open={open} onOpenChange={setOpen}><SheetContent side="left" className="w-72 p-0"><SheetTitle className="sr-only">Workspace navigation</SheetTitle><SheetDescription className="sr-only">Navigate your TrustCheck workspace.</SheetDescription><Sidebar onNavigate={() => setOpen(false)}/></SheetContent></Sheet>
    <main className={cn('min-w-0 min-h-screen', collapsed ? 'lg:ml-20' : 'lg:ml-64')}>
      {user?.is_anonymous && <div className="border-b border-blue-100 bg-blue-50 px-5 py-3 text-xs leading-5 text-blue-900 sm:px-8"><strong>Guest workspace.</strong> No sign-up required. Keep this browser session to return to your files. Signing out or clearing browser data loses access.</div>}
      {children}
    </main>
  </div>;
}
