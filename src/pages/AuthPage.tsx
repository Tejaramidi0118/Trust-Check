import { SessionLoading } from '@/components/auth/SessionLoading';
import { EvidenceOrbit } from '@/components/visuals/EvidenceOrbit';
import { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Shield, Eye, EyeOff, Loader2 } from 'lucide-react';
import { toast } from 'sonner';

export default function AuthPage() {
  const { user, loading, signIn, signUp, signInAsGuest } = useAuth();
  const navigate = useNavigate();
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [guestSubmitting, setGuestSubmitting] = useState(false);

  if (loading) return <SessionLoading />;

  if (user) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);

    try {
      if (isLogin) {
        const { error } = await signIn(email, password);
        if (error) {
          toast.error(error.message);
        } else {
          toast.success('Welcome back!');
          navigate('/dashboard');
        }
      } else {
        const { error } = await signUp(email, password, displayName);
        if (error) {
          toast.error(error.message);
        } else {
          toast.success('Registration successful! Please check your email to confirm your account before logging in.', {
            duration: 6000,
          });
          // Do NOT navigate to dashboard if email confirmation is required by Supabase settings
          // Stay on login page or switch to login mode
          setIsLogin(true);
        }
      }
    } catch {
      toast.error('Could not connect. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleGuest = async () => {
    setGuestSubmitting(true);
    try {
      const { error } = await signInAsGuest();
      if (error) throw error;
      navigate('/dashboard');
    } catch (error) {
      toast.error(error instanceof Error && error.message.toLowerCase().includes('anonymous')
        ? 'Guest access is not enabled yet. Please sign in or try again later.'
        : 'Could not start your guest session. Please try again.');
    } finally {
      setGuestSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen grid items-center bg-background p-5 lg:grid-cols-2 lg:gap-12 lg:p-16">
      <section className="hidden lg:block"><span className="eyebrow">TRUSTCHECK / EVIDENCE WORKSPACE</span><h1 className="mt-8 text-5xl font-semibold leading-tight">Clarity starts<br/>with <span className="text-primary">better evidence.</span></h1><p className="mt-6 max-w-md text-lg leading-8 text-muted-foreground">Explore sources. Question the context. Keep a clear record of what you find.</p><EvidenceOrbit/></section><div className="w-full max-w-md mx-auto">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center h-16 w-16 rounded-2xl bg-primary/10 mb-4">
            <Shield className="h-8 w-8 text-primary" />
          </div>
          <h1 className="text-2xl font-bold text-foreground">TrustCheck AI</h1>
          <p className="text-muted-foreground text-sm mt-1">
            Your workspace for claims, sources, and media
          </p>
        </div>

        {/* Auth Form */}
        <div className="forensic-card p-6">
          <Button type="button" className="w-full" size="lg" disabled={submitting || guestSubmitting} onClick={handleGuest}>
            {guestSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            {guestSubmitting ? 'Opening your workspace…' : 'Continue as guest'}
          </Button>
          <p className="mt-3 text-center text-xs leading-5 text-muted-foreground">No email or password needed. Your guest workspace is private to this browser session. Signing out or clearing browser data loses access; it does not delete saved files.</p>
          <div className="my-6 flex items-center gap-3 text-xs text-muted-foreground"><span className="h-px flex-1 bg-border"/>or use an account<span className="h-px flex-1 bg-border"/></div>
          <h2 className="text-lg font-semibold text-foreground mb-6 text-center">
            {isLogin ? 'Sign In' : 'Create Account'}
          </h2>

          <form onSubmit={handleSubmit} className="space-y-4">
            {!isLogin && (
              <div className="space-y-2">
                <Label htmlFor="displayName">Display Name</Label>
                <Input
                  id="displayName"
                  type="text"
                  placeholder="Your name"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  required={!isLogin}
                />
              </div>
            )}

            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  minLength={6}
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-0 top-0 h-full px-3"
                  onClick={() => setShowPassword(!showPassword)}
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4 text-muted-foreground" />
                  ) : (
                    <Eye className="h-4 w-4 text-muted-foreground" />
                  )}
                </Button>
              </div>
            </div>

            <Button
              type="submit"
              variant="forensic"
              className="w-full"
              disabled={submitting || guestSubmitting}
            >
              {submitting ? (
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
              ) : null}
              {isLogin ? 'Sign In' : 'Create Account'}
            </Button>
          </form>

          <div className="mt-6 text-center">
            <button
              type="button"
              className="text-sm text-primary hover:underline"
              onClick={() => setIsLogin(!isLogin)}
            >
              {isLogin
                ? "Don't have an account? Sign up"
                : 'Already have an account? Sign in'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
