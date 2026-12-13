import { Header } from '@/components/layout/Header';
import { useAuth } from '@/contexts/AuthContext';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Link } from 'react-router-dom';

export default function SettingsPage() {
  const { user } = useAuth();
  return (
    <div className="min-h-screen">
      <Header title="Settings" subtitle="Your account and workspace access" />
      <main className="p-6 max-w-3xl space-y-6">
        <Card>
          <CardHeader><CardTitle>{user?.is_anonymous ? 'Guest workspace' : 'Your account'}</CardTitle></CardHeader>
          <CardContent className="space-y-3 break-words">
            {user?.is_anonymous ? (
              <p>Keep this browser session to return to your cases. Signing out or clearing site data will remove your access.</p>
            ) : (
              <dl>
                <dt className="text-muted-foreground">Email</dt>
                <dd>{user?.email}</dd>
              </dl>
            )}
            <Link className="inline-block text-primary underline" to="/cases">View your cases</Link>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
