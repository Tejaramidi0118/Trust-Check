import { Navigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { SessionLoading } from './SessionLoading';

interface ProtectedRouteProps {
  children: React.ReactNode;
}

export function ProtectedRoute({ children }: ProtectedRouteProps) {
  const { user, loading } = useAuth();

  if (loading) return <SessionLoading />;

  if (!user) {
    return <Navigate to="/auth" replace />;
  }

  return <>{children}</>;
}
