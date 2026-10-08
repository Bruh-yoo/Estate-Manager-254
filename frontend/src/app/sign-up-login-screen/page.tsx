'use client';
/**
 * Estate Manager — Login / Register Page
 *
 * Dark luminous green theme authentication.
 * Adapts heading based on portal selection from landing page.
 */
import React, { useState, useEffect, Suspense } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Eye, EyeOff, ArrowRight, Loader2, Leaf, ArrowLeft } from 'lucide-react';
import { toast } from 'sonner';
import { useRouter, useSearchParams } from 'next/navigation';
import Image from 'next/image';
import { motion, AnimatePresence } from 'framer-motion';
import { useAuthStore } from '@/store/authStore';
import { authApi } from '@/lib/api/auth';
import { PORTALS, PortalId, usePortal } from '@/context/PortalContext';
import type { SilverBirchRole } from '@/types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Separator } from '@/components/ui/separator';
import { MfaChallenge } from '@/components/auth/MfaChallenge';
import { Skeleton } from '@/components/ui/skeleton';

// Validation Schemas
const loginSchema = z.object({
  email: z.string().email('Please enter a valid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  rememberMe: z.boolean().optional(),
});

const registerSchema = z
  .object({
    first_name: z.string().min(2, 'First name required'),
    last_name: z.string().min(2, 'Last name required'),
    email: z.string().email('Please enter a valid email address'),
    phone: z.string().optional(),
    password: z.string().min(8, 'Password must be at least 8 characters'),
    confirmPassword: z.string(),
  })
  .refine(d => d.password === d.confirmPassword, {
    message: 'Passwords do not match',
    path: ['confirmPassword'],
  });

type LoginFormData = z.infer<typeof loginSchema>;
type RegisterFormData = z.infer<typeof registerSchema>;

// Role → Portal Route Mapping
const ROLE_ROUTES: Record<SilverBirchRole, string> = {
  superadmin: '/estate-manager-dashboard',
  admin: '/estate-manager-dashboard',
  finance: '/financial-management',
  board: '/board-portal',
  security: '/security-portal',
  member: '/member-portal',
};

// Login Form
function LoginForm({ portalId }: { portalId: PortalId | null }) {
  const [showPassword, setShowPassword] = useState(false);
  const router = useRouter();
  const { login, isLoading, user, mfaRequired, mfaToken, resetMfaState } = useAuthStore();
  const { clearSelection } = usePortal();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
  });

  const portalInfo = portalId ? PORTALS[portalId] : null;

  const onSubmit = async (data: LoginFormData) => {
    try {
      await login(data.email, data.password);
      const state = useAuthStore.getState();

      if (state.mfaRequired) {
        return;
      }

      const userRole = (state.user?.role ?? 'member') as SilverBirchRole;

      // Check if user has access to selected portal
      if (portalId) {
        const hasAccess = checkPortalAccess(userRole, portalId);

        if (!hasAccess) {
          // User doesn't have access - show error and options
          toast.error(`Your account doesn't have access to the ${portalInfo?.name} portal.`);
          // Clear selection and let them choose again
          clearSelection();
          return;
        }
      }

      // Navigate based on user's role
      toast.success(`Welcome back! Redirecting to your portal…`);

      // If portal was selected and user has access, prefer that portal's route
      if (portalId && checkPortalAccess(userRole, portalId)) {
        const portal = PORTALS[portalId];
        router.push(portal.route);
      } else {
        // Use default route for role
        const defaultRoute = ROLE_ROUTES[userRole] ?? '/estate-manager-dashboard';
        router.push(defaultRoute);
      }
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Invalid credentials. Please try again.';
      toast.error(message);
    }
  };

  const handleMfaSuccess = () => {
    const state = useAuthStore.getState();
    const userRole = (state.user?.role ?? 'member') as SilverBirchRole;

    if (portalId && checkPortalAccess(userRole, portalId)) {
      router.push(PORTALS[portalId].route);
    } else {
      const defaultRoute = ROLE_ROUTES[userRole] ?? '/estate-manager-dashboard';
      router.push(defaultRoute);
    }
  };

  if (mfaRequired && mfaToken) {
    return (
      <div className="space-y-4">
        <MfaChallenge mfaToken={mfaToken} onSuccess={handleMfaSuccess} />
        <Button variant="ghost" className="w-full" onClick={resetMfaState}>
          Back to Login
        </Button>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
      <div className="space-y-1.5">
        <Label htmlFor="email">Email Address</Label>
        <Input
          id="email"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          aria-invalid={!!errors.email}
          {...register('email')}
        />
        {errors.email && (
          <p className="text-xs text-[var(--danger)]" role="alert">
            {errors.email.message}
          </p>
        )}
      </div>

      <div className="space-y-1.5">
        <div className="flex items-center justify-between">
          <Label htmlFor="password">Password</Label>
          <button
            type="button"
            className="text-xs font-medium text-[var(--accent)] hover:underline"
          >
            Forgot password?
          </button>
        </div>
        <div className="relative">
          <Input
            id="password"
            type={showPassword ? 'text' : 'password'}
            autoComplete="current-password"
            placeholder="••••••••"
            className="pr-10"
            aria-invalid={!!errors.password}
            {...register('password')}
          />
          <button
            type="button"
            onClick={() => setShowPassword(!showPassword)}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-colors"
            aria-label={showPassword ? 'Hide password' : 'Show password'}
          >
            {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
          </button>
        </div>
        {errors.password && (
          <p className="text-xs text-[var(--danger)]" role="alert">
            {errors.password.message}
          </p>
        )}
      </div>

      <div className="flex items-center gap-2">
        <input
          id="rememberMe"
          type="checkbox"
          className="w-4 h-4 rounded border-[var(--border-strong)] accent-[var(--accent)]"
          {...register('rememberMe')}
        />
        <Label htmlFor="rememberMe" className="font-normal text-[var(--text-muted)] cursor-pointer">
          Remember me for 30 days
        </Label>
      </div>

      <Button type="submit" disabled={isLoading} className="w-full py-3 text-base h-12">
        {isLoading ? (
          <>
            <Loader2 size={18} className="animate-spin" /> Signing in…
          </>
        ) : (
          <>
            <span>{portalInfo ? `Sign in to ${portalInfo.name}` : 'Sign In'}</span>
            <ArrowRight size={18} />
          </>
        )}
      </Button>
    </form>
  );
}

// Register Form
function RegisterForm({ onSuccess }: { onSuccess: () => void }) {
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = async (data: RegisterFormData) => {
    setIsLoading(true);
    try {
      const result = await authApi.register({
        email: data.email,
        password: data.password,
        first_name: data.first_name,
        last_name: data.last_name,
        phone: data.phone,
      });
      if (result && result.user_id) {
        toast.success('Account created! Please sign in.');
        onSuccess();
      } else {
        toast.error('Registration failed.');
      }
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Registration failed. Please try again.';
      toast.error(message);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
      <div className="grid grid-cols-2 gap-3">
        <div className="space-y-1.5">
          <Label htmlFor="first_name">First Name</Label>
          <Input
            id="first_name"
            placeholder="John"
            aria-invalid={!!errors.first_name}
            {...register('first_name')}
          />
          {errors.first_name && (
            <p className="text-xs text-[var(--danger)]" role="alert">
              {errors.first_name.message}
            </p>
          )}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="last_name">Last Name</Label>
          <Input
            id="last_name"
            placeholder="Doe"
            aria-invalid={!!errors.last_name}
            {...register('last_name')}
          />
          {errors.last_name && (
            <p className="text-xs text-[var(--danger)]" role="alert">
              {errors.last_name.message}
            </p>
          )}
        </div>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="reg-email">Email Address</Label>
        <Input
          id="reg-email"
          type="email"
          placeholder="you@example.com"
          aria-invalid={!!errors.email}
          {...register('email')}
        />
        {errors.email && (
          <p className="text-xs text-[var(--danger)]" role="alert">
            {errors.email.message}
          </p>
        )}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="phone">Phone (optional)</Label>
        <Input id="phone" type="tel" placeholder="+254 7XX XXX XXX" {...register('phone')} />
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="reg-password">Password</Label>
        <div className="relative">
          <Input
            id="reg-password"
            type={showPassword ? 'text' : 'password'}
            placeholder="Min. 8 characters"
            className="pr-10"
            aria-invalid={!!errors.password}
            {...register('password')}
          />
          <button
            type="button"
            onClick={() => setShowPassword(!showPassword)}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-[var(--text-muted)] hover:text-[var(--text-primary)]"
            aria-label={showPassword ? 'Hide password' : 'Show password'}
          >
            {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
          </button>
        </div>
        {errors.password && (
          <p className="text-xs text-[var(--danger)]" role="alert">
            {errors.password.message}
          </p>
        )}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="confirmPassword">Confirm Password</Label>
        <Input
          id="confirmPassword"
          type="password"
          placeholder="Repeat password"
          aria-invalid={!!errors.confirmPassword}
          {...register('confirmPassword')}
        />
        {errors.confirmPassword && (
          <p className="text-xs text-[var(--danger)]" role="alert">
            {errors.confirmPassword.message}
          </p>
        )}
      </div>
      <Button type="submit" disabled={isLoading} className="w-full h-12 text-base">
        {isLoading ? (
          <>
            <Loader2 size={18} className="animate-spin" /> Creating account…
          </>
        ) : (
          'Create Account'
        )}
      </Button>
    </form>
  );
}

/**
 * Check if a role has access to a specific portal
 * This is a frontend hint only — backend enforces authorization
 */
function checkPortalAccess(role: SilverBirchRole, portalId: PortalId): boolean {
  switch (portalId) {
    case 'administration':
      // Administration access for superadmin, admin, finance
      return ['superadmin', 'admin', 'finance'].includes(role);
    case 'board':
      // Board access for board members
      return role === 'board';
    case 'resident':
      // Resident access for members and security
      return ['member', 'security'].includes(role);
    default:
      return false;
  }
}

// Get portal info for heading
function getPortalHeading(portalId: PortalId | null): { title: string; description: string } {
  if (!portalId) {
    return {
      title: 'Welcome back',
      description: 'Sign in to your Estate Manager portal',
    };
  }

  const portal = PORTALS[portalId];
  return {
    title: `${portal.name} Portal`,
    description: `Sign in to your ${portal.name.toLowerCase()} account`,
  };
}

// Loading skeleton for Suspense
function AuthPageSkeleton() {
  return (
    <div className="min-h-screen flex bg-[var(--bg-base)]">
      <div className="hidden lg:flex lg:w-1/2 xl:w-3/5 flex-col justify-between p-12 relative overflow-hidden">
        <div className="flex items-center gap-3">
          <Skeleton className="w-12 h-12 rounded-2xl bg-[var(--bg-card)]" />
          <div>
            <Skeleton className="h-5 w-32 bg-[var(--bg-card)]" />
            <Skeleton className="h-3 w-24 mt-1 bg-[var(--bg-card)]" />
          </div>
        </div>
        <div className="space-y-4">
          <Skeleton className="h-10 w-64 bg-[var(--bg-card)]" />
          <Skeleton className="h-6 w-96 bg-[var(--bg-card)]" />
        </div>
      </div>
      <div className="flex-1 flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md space-y-6">
          <Skeleton className="h-8 w-48 bg-[var(--bg-card)]" />
          <Skeleton className="h-96 w-full bg-[var(--bg-card)]" />
        </div>
      </div>
    </div>
  );
}

// Main content component that uses useSearchParams
function AuthPageContent() {
  const [activeTab, setActiveTab] = useState<'login' | 'register'>('login');
  const searchParams = useSearchParams();
  const router = useRouter();
  const { setSelectedPortal, clearSelection } = usePortal();

  // Get portal from URL
  const portalParam = searchParams.get('portal');
  const portalId = portalParam && portalParam in PORTALS ? (portalParam as PortalId) : null;

  // Initialize portal context from URL
  useEffect(() => {
    if (portalId) {
      setSelectedPortal(portalId);
    }
  }, [portalId, setSelectedPortal]);

  const heading = getPortalHeading(portalId);
  const portalInfo = portalId ? PORTALS[portalId] : null;

  const handleChangePortal = () => {
    clearSelection();
    router.push('/');
  };

  return (
    <div className="min-h-screen flex bg-[var(--bg-base)]">
      {/* Left panel — branding */}
      <motion.div
        initial={{ opacity: 0, x: -40 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ duration: 0.5, ease: 'easeOut' }}
        className="hidden lg:flex lg:w-1/2 xl:w-3/5 flex-col justify-between p-12 relative overflow-hidden"
      >
        {/* Background glow */}
        <div className="absolute inset-0 pointer-events-none atmosphere-glow" />

        {/* Logo */}
        <div className="relative z-10 flex items-center gap-3">
          <div className="w-12 h-12 rounded-2xl bg-[var(--accent-soft)] border border-[var(--border-strong)] flex items-center justify-center overflow-hidden">
            <Image
              src="/assets/images/EM_LOGO-1784445160595.png"
              alt="Estate Manager logo"
              width={44}
              height={44}
              className="object-contain"
            />
          </div>
          <div>
            <p className="text-[var(--text-primary)] font-bold text-lg leading-tight">
              Estate Manager
            </p>
            <p className="text-[var(--text-muted)] text-xs">Gated Community Platform</p>
          </div>
        </div>

        {/* Hero text */}
        <div className="relative z-10">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2, duration: 0.5 }}
          >
            {portalInfo ? (
              <Badge variant="accent" className="mb-4 text-xs">
                {portalInfo.tagline}
              </Badge>
            ) : (
              <Badge variant="accent" className="mb-4 text-xs">
                <Leaf size={10} /> Kenyan Gated Communities
              </Badge>
            )}
            <h1 className="text-4xl xl:text-5xl font-bold text-[var(--text-primary)] leading-tight mb-4">
              Manage your estate
              <br />
              <span style={{ color: 'var(--accent)' }}>smarter.</span>
            </h1>
            <p className="text-[var(--text-secondary)] text-lg leading-relaxed max-w-md">
              Enterprise-grade estate management for Kenyan gated communities. Members, levies,
              security, and governance — all in one platform.
            </p>
          </motion.div>

          {/* Feature pills */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4, duration: 0.5 }}
            className="flex flex-wrap gap-2 mt-8"
          >
            {[
              'M-Pesa Payments',
              'CCTV Monitoring',
              'Board Governance',
              'Levy Management',
              'Visitor Gate Logs',
            ].map(f => (
              <span
                key={f}
                className="px-3 py-1.5 rounded-full text-xs font-medium text-[var(--text-secondary)] border border-[var(--border-strong)] bg-[var(--accent-soft)]"
              >
                {f}
              </span>
            ))}
          </motion.div>
        </div>

        {/* Bottom tagline */}
        <div className="relative z-10">
          <p className="text-[var(--text-muted)] text-xs">© 2026 Estate Manager · Nairobi, Kenya</p>
        </div>
      </motion.div>

      {/* Right panel — auth form */}
      <motion.div
        initial={{ opacity: 0, x: 40 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ duration: 0.5, ease: 'easeOut' }}
        className="flex-1 flex items-center justify-center p-6 sm:p-10"
      >
        <div className="w-full max-w-md">
          {/* Mobile logo */}
          <div className="flex items-center gap-3 mb-8 lg:hidden">
            <div className="w-10 h-10 rounded-xl bg-[var(--accent-soft)] border border-[var(--border-strong)] flex items-center justify-center overflow-hidden">
              <Image
                src="/assets/images/EM_LOGO-1784445160595.png"
                alt="Estate Manager logo"
                width={40}
                height={40}
                className="object-contain"
              />
            </div>
            <div>
              <p className="font-bold text-[var(--text-primary)]">Estate Manager</p>
              <p className="text-xs text-[var(--text-muted)]">Gated Community Platform</p>
            </div>
          </div>

          {/* Change portal link */}
          {portalInfo && (
            <motion.button
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              onClick={handleChangePortal}
              className="flex items-center gap-2 text-sm text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-colors mb-6"
            >
              <ArrowLeft size={16} />
              Choose a different portal
            </motion.button>
          )}

          <Card className="bg-[var(--bg-card)] border-[var(--border-subtle)] shadow-xl">
            <CardHeader className="pb-4">
              <CardTitle className="text-2xl text-[var(--text-primary)]">{heading.title}</CardTitle>
              <CardDescription className="text-[var(--text-muted)]">
                {heading.description}
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Tabs value={activeTab} onValueChange={v => setActiveTab(v as 'login' | 'register')}>
                <TabsList className="w-full mb-6 bg-[var(--bg-surface)]">
                  <TabsTrigger
                    value="login"
                    className="flex-1 data-[state=active]:bg-[var(--accent)] data-[state=active]:text-[var(--bg-base)]"
                  >
                    Sign In
                  </TabsTrigger>
                  <TabsTrigger
                    value="register"
                    className="flex-1 data-[state=active]:bg-[var(--accent)] data-[state=active]:text-[var(--bg-base)]"
                  >
                    Register
                  </TabsTrigger>
                </TabsList>

                <AnimatePresence mode="wait">
                  <motion.div
                    key={activeTab}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -8 }}
                    transition={{ duration: 0.2 }}
                  >
                    <TabsContent
                      value="login"
                      forceMount
                      className={activeTab !== 'login' ? 'hidden' : ''}
                    >
                      <LoginForm portalId={portalId} />
                    </TabsContent>
                    <TabsContent
                      value="register"
                      forceMount
                      className={activeTab !== 'register' ? 'hidden' : ''}
                    >
                      <RegisterForm onSuccess={() => setActiveTab('login')} />
                    </TabsContent>
                  </motion.div>
                </AnimatePresence>
              </Tabs>

              <Separator className="my-6 bg-[var(--border-subtle)]" />
              <p className="text-center text-xs text-[var(--text-muted)]">
                {activeTab === 'login' ? (
                  <>
                    Don&apos;t have an account?{' '}
                    <button
                      onClick={() => setActiveTab('register')}
                      className="text-[var(--accent)] font-semibold hover:underline"
                    >
                      Register
                    </button>
                  </>
                ) : (
                  <>
                    Already have an account?{' '}
                    <button
                      onClick={() => setActiveTab('login')}
                      className="text-[var(--accent)] font-semibold hover:underline"
                    >
                      Sign in
                    </button>
                  </>
                )}
              </p>
            </CardContent>
          </Card>
        </div>
      </motion.div>
    </div>
  );
}

// Page component with Suspense boundary
export default function SignUpLoginPage() {
  return (
    <Suspense fallback={<AuthPageSkeleton />}>
      <AuthPageContent />
    </Suspense>
  );
}
