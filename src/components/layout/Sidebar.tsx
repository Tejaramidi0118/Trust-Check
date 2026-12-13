import { Link, useLocation } from 'react-router-dom';
import { ShieldCheck, FolderOpen, Upload, FileSearch, LayoutDashboard, Settings, PanelLeftClose, PanelLeftOpen, FileText, Search, FlaskConical } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
const navItems = [
  { icon: LayoutDashboard, label: 'Overview', path: '/dashboard' },
  { icon: Search, label: 'Claim verifier', path: '/verify-claim' },
  { icon: Upload, label: 'Media evidence', path: '/upload' },
  { icon: FolderOpen, label: 'Cases', path: '/cases' },
  { icon: FileSearch, label: 'Analysis history', path: '/analysis' },
  { icon: FileText, label: 'Reports', path: '/reports' },
  { icon: Settings, label: 'Settings', path: '/settings' },
];
export function Sidebar({ collapsed = false, onToggle, onNavigate }: { collapsed?: boolean; onToggle?: () => void; onNavigate?: () => void }) {
  const location = useLocation();
  return <div className="flex h-full flex-col bg-sidebar">
    <div className="flex h-24 shrink-0 items-center justify-between px-5">
      <Link to="/dashboard" onClick={onNavigate} className="flex items-center gap-3" aria-label="TrustCheck overview">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary text-white"><ShieldCheck size={23} /></span>
        {!collapsed && <span className="text-lg font-bold tracking-tight">TrustCheck<span className="ml-1 text-primary">AI</span><span className="block text-[10px] font-medium tracking-[.16em] text-muted-foreground">EVIDENCE WORKSPACE</span></span>}
      </Link>
    </div>
    {!collapsed && <p className="px-6 pb-3 pt-4 text-[10px] font-semibold tracking-[.16em] text-muted-foreground">WORKSPACE</p>}
    <nav aria-label="Main navigation" className="flex-1 space-y-1 overflow-y-auto px-3">
      {navItems.map(({icon: Icon, ...item}) => {
        const active = location.pathname === item.path || (item.path !== '/dashboard' && location.pathname.startsWith(item.path + '/'));
        return <Link key={item.path} to={item.path} title={collapsed ? item.label : undefined} onClick={onNavigate} aria-current={active ? 'page' : undefined} className={cn('flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium transition-colors', active ? 'bg-primary/10 text-primary' : 'text-sidebar-foreground hover:bg-muted', collapsed && 'justify-center')}><Icon className="h-[18px] w-[18px] shrink-0" />{!collapsed && item.label}{active && !collapsed && <span className="ml-auto h-1.5 w-1.5 rounded-full bg-primary" />}</Link>;
      })}
    </nav>
    {!collapsed && <div className="m-4 rounded-xl border border-blue-100 bg-blue-50/60 p-4"><FlaskConical className="mb-2 h-4 w-4 text-primary" /><p className="text-xs font-semibold">Evidence before conclusions</p><p className="mt-1 text-xs leading-relaxed text-muted-foreground">Media screening is experimental. Always review the original sources.</p></div>}
    {onToggle && <Button variant="ghost" onClick={onToggle} className="m-3 hidden lg:flex" aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>{collapsed ? <PanelLeftOpen size={18}/> : <><PanelLeftClose size={18}/><span className="ml-2 text-xs">Collapse sidebar</span></>}</Button>}
  </div>;
}
