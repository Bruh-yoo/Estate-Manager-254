'use client';
/**
 * SilverBirch Estate Manager — Login / Register Page
 * Updated to use shadcn/ui components + Framer Motion page transitions
 */
import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Eye, EyeOff, Copy, Check, ArrowRight, Loader2, Leaf } from 'lucide-react';
import { toast } from 'sonner';
import { useRouter } from 'next/navigation';
import Image from 'next/image';
import { motion, AnimatePresence } from 'framer-motion';
import { useAuthStore } from '@/store/authStore';
import { authApi } from '@/lib/api/auth';
import type { SilverBirchRole } from '@/types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { MfaChallenge } from '@/components/auth/MfaChallenge';

// ─── Validation Schemas ───────────────────────────────────────────────────────

const loginSchema = z.object({
  email: z.string().email('Please enter a valid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  rememberMe: z.boolean().optional(),
});

const registerSchema = z.object({
  first_name: z.string().min(2, 'First name required'),
  last_name: z.string().min(2, 'Last name required'),
  email: z.string().email('Please enter a valid email address'),
  phone: z.string().optional(),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  confirmPassword: z.string(),
}).refine((d) => d.password === d.confirmPassword, {
  message: 'Passwords do not match',
  path: ['confirmPassword'],
});

type LoginFormData = z.infer<typeof loginSchema>;
type RegisterFormData = z.infer<typeof registerSchema>;

// ─── Role → Portal Route Mapping ─────────────────────────────────────────────

const ROLE_ROUTES: Record<SilverBirchRole, string> = {
  superadmin: '/estate-manager-dashboard',
  admin: '/estate-manager-dashboard',
  finance: '/financial-management',
  board: '/board-portal',
  security: '/security-portal',
  member: '/member-portal',
};

// ─── Demo Credentials ─────────────────────────────────────────────────────────

const DEMO_CREDENTIALS = [
  { role: 'Admin', email: 'admin@silverbirch.co.ke', password: 'Admin@2026', silverbirchRole: 'admin' as SilverBirchRole },
  { role: 'Finance', email: 'finance@silverbirch.co.ke', password: 'Finance@2026', silverbirchRole: 'finance' as SilverBirchRole },
  { role: 'Board Member', email: 'board@silverbirch.co.ke', password: 'Board@2026', silverbirchRole: 'board' as SilverBirchRole },
  { role: 'Security', email: 'security@silverbirch.co.ke', password: 'Security@2026', silverbirchRole: 'security' as SilverBirchRole },
  { role: 'Member', email: 'member@silverbirch.co.ke', password: 'Member@2026', silverbirchRole: 'member' as SilverBirchRole },
];

// ─── Login Form ───────────────────────────────────────────────────────────────

function LoginForm() {
  const [showPassword, setShowPassword] = useState(false);
  const [copiedField, setCopiedField] = useState<string | null>(null);
  const router = useRouter();
  const { login, isLoading, user, mfaRequired, mfaToken, resetMfaState } = useAuthStore();

  const { register, handleSubmit, setValue, formState: { errors } } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
  });

  const handleCopy = async (text: string, fieldId: string) => {
    await navigator.clipboard.writeText(text);
    setCopiedField(fieldId);
    setTimeout(() => setCopiedField(null), 1500);
  };

  const handleAutofill = (email: string, password: string) => {
    setValue('email', email, { shouldValidate: true });
    setValue('password', password, { shouldValidate: true });
  };

  const onSubmit = async (data: LoginFormData) => {
    try {
      await login(data.email, data.password);
      const state = useAuthStore.getState();

      if (state.mfaRequired) {
        return; // MfaChallenge will take over
      }

      const role = (state.user?.role ?? 'member') as SilverBirchRole;
      toast.success(`Welcome back! Redirecting to your portal…`);
      router.push(ROLE_ROUTES[role] ?? '/estate-manager-dashboard');
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Invalid credentials. Please try again.';
      toast.error(message);
    }
  };

  const handleMfaSuccess = () => {
    const state = useAuthStore.getState();
    const role = (state.user?.role ?? 'member') as SilverBirchRole;
    router.push(ROLE_ROUTES[role] ?? '/estate-manager-dashboard');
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

  void user;

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
      <div className="space-y-1.5">
        <Label htmlFor="email">Email Address</Label>
        <Input
          id="email"
          type="email"
          autoComplete="email"
          placeholder="you@silverbirch.co.ke"
          aria-invalid={!!errors.email}
          {...register('email')}
        />
        {errors.email && (
          <p className="text-xs text-danger" role="alert">{errors.email.message}</p>
        )}
      </div>

      <div className="space-y-1.5">
        <div className="flex items-center justify-between">
          <Label htmlFor="password">Password</Label>
          <button type="button" className="text-xs font-medium text-accent hover:underline">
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
            className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
            aria-label={showPassword ? 'Hide password' : 'Show password'}
          >
            {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
          </button>
        </div>
        {errors.password && (
          <p className="text-xs text-danger" role="alert">{errors.password.message}</p>
        )}
      </div>

      <div className="flex items-center gap-2">
        <input
          id="rememberMe"
          type="checkbox"
          className="w-4 h-4 rounded border-input accent-accent"
          {...register('rememberMe')}
        />
        <Label htmlFor="rememberMe" className="font-normal text-muted-foreground cursor-pointer">
          Remember me for 30 days
        </Label>
      </div>

      <Button type="submit" disabled={isLoading} className="w-full py-3 text-base h-12">
        {isLoading ? (
          <><Loader2 size={18} className="animate-spin" /> Signing in…</>
        ) : (
          <><span>Sign In</span><ArrowRight size={18} /></>
        )}
      </Button>

      {/* Demo credentials */}
      <div className="mt-4 border border-border rounded-xl overflow-hidden">
        <div className="bg-muted px-4 py-2.5 flex items-center justify-between">
          <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Demo Accounts</span>
          <span className="text-xs text-muted-foreground">Click to autofill</span>
        </div>
        <div className="divide-y divide-border">
          {DEMO_CREDENTIALS.map((cred) => (
            <div
              key={cred.silverbirchRole}
              onClick={() => handleAutofill(cred.email, cred.password)}
              className="flex items-center gap-3 px-4 py-2.5 hover:bg-muted/50 transition-colors cursor-pointer group"
              role="button"
              tabIndex={0}
              onKeyDown={(e) => e.key === 'Enter' && handleAutofill(cred.email, cred.password)}
            >
              <div className="flex-1 min-w-0">
                <p className="text-xs font-semibold text-foreground">{cred.role}</p>
                <p className="text-xs text-muted-foreground truncate">{cred.email}</p>
              </div>
              <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                <button
                  type="button"
                  onClick={(e) => { e.stopPropagation(); handleCopy(cred.email, `email-${cred.silverbirchRole}`); }}
                  className="p-1 rounded hover:bg-border transition-colors"
                  title="Copy email"
                  aria-label={`Copy ${cred.role} email`}
                >
                  {copiedField === `email-${cred.silverbirchRole}` ? (
                    <Check size={12} className="text-success" />
                  ) : (
                    <Copy size={12} className="text-muted-foreground" />
                  )}
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </form>
  );
}

// ─── Register Form ────────────────────────────────────────────────────────────

function RegisterForm({ onSuccess }: { onSuccess: () => void }) {
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const { register, handleSubmit, formState: { errors } } = useForm<RegisterFormData>({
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
      if (result && result.data && result.data.user_id) {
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
          <Input id="first_name" placeholder="John" aria-invalid={!!errors.first_name} {...register('first_name')} />
          {errors.first_name && <p className="text-xs text-danger" role="alert">{errors.first_name.message}</p>}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="last_name">Last Name</Label>
          <Input id="last_name" placeholder="Kamau" aria-invalid={!!errors.last_name} {...register('last_name')} />
          {errors.last_name && <p className="text-xs text-danger" role="alert">{errors.last_name.message}</p>}
        </div>
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="reg-email">Email Address</Label>
        <Input id="reg-email" type="email" placeholder="you@silverbirch.co.ke" aria-invalid={!!errors.email} {...register('email')} />
        {errors.email && <p className="text-xs text-danger" role="alert">{errors.email.message}</p>}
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
            className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
            aria-label={showPassword ? 'Hide password' : 'Show password'}
          >
            {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
          </button>
        </div>
        {errors.password && <p className="text-xs text-danger" role="alert">{errors.password.message}</p>}
      </div>
      <div className="space-y-1.5">
        <Label htmlFor="confirmPassword">Confirm Password</Label>
        <Input id="confirmPassword" type="password" placeholder="Repeat password" aria-invalid={!!errors.confirmPassword} {...register('confirmPassword')} />
        {errors.confirmPassword && <p className="text-xs text-danger" role="alert">{errors.confirmPassword.message}</p>}
      </div>
      <Button type="submit" disabled={isLoading} className="w-full h-12 text-base">
        {isLoading ? <><Loader2 size={18} className="animate-spin" /> Creating account…</> : 'Create Account'}
      </Button>
    </form>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function SignUpLoginPage() {
  const [activeTab, setActiveTab] = useState<'login' | 'register'>('login');

  return (
    <div className="min-h-screen flex bg-background">
      {/* Left panel — branding */}
      <motion.div
        initial={{ opacity: 0, x: -40 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ duration: 0.5, ease: 'easeOut' }}
        className="hidden lg:flex lg:w-1/2 xl:w-3/5 flex-col justify-between p-12 relative overflow-hidden gradient-primary"
      >
        {/* Background blobs */}
        <div className="absolute inset-0 pointer-events-none">
          <div className="absolute top-1/4 left-1/4 w-96 h-96 rounded-full opacity-10"
            style={{ background: 'radial-gradient(circle, #35A839 0%, transparent 70%)' }} />
          <div className="absolute bottom-1/4 right-1/4 w-64 h-64 rounded-full opacity-10"
            style={{ background: 'radial-gradient(circle, #C0C0C0 0%, transparent 70%)' }} />
        </div>

        {/* Logo */}
        <div className="relative z-10 flex items-center gap-3">
          <div className="w-12 h-12 rounded-2xl bg-white/10 border border-white/20 flex items-center justify-center overflow-hidden">
            <Image src="/assets/images/EM_LOGO-1784445160595.png" alt="Estate Manager logo" width={44} height={44} className="object-contain" />
          </div>
          <div>
            <p className="text-white font-bold text-lg leading-tight">Estate Manager</p>
            <p className="text-white/50 text-xs">Gated Community Platform</p>
          </div>
        </div>

        {/* Hero text */}
        <div className="relative z-10">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2, duration: 0.5 }}
          >
            <Badge variant="accent" className="mb-4 text-xs">
              <Leaf size={10} /> Kenyan Gated Communities
            </Badge>
            <h1 className="text-4xl xl:text-5xl font-bold text-white leading-tight mb-4">
              Manage your estate<br />
              <span style={{ color: '#4ADE00' }}>smarter.</span>
            </h1>
            <p className="text-white/60 text-lg leading-relaxed max-w-md">
              Enterprise-grade estate management for Kenyan gated communities.
              Members, levies, security, and governance — all in one platform.
            </p>
          </motion.div>

          {/* Feature pills */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4, duration: 0.5 }}
            className="flex flex-wrap gap-2 mt-8"
          >
            {['M-Pesa Payments', 'CCTV Monitoring', 'Board Governance', 'Levy Management', 'Visitor Gate Logs'].map((f) => (
              <span key={f} className="px-3 py-1.5 rounded-full text-xs font-semibold text-white/80 border border-white/20 bg-white/5">
                {f}
              </span>
            ))}
          </motion.div>
        </div>

        {/* Bottom tagline */}
        <div className="relative z-10">
          <p className="text-white/30 text-xs">© 2026 Estate Manager · Nairobi, Kenya</p>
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
            <div className="w-10 h-10 rounded-xl overflow-hidden border border-border">
              <Image src="/assets/images/EM_LOGO-1784445160595.png" alt="Estate Manager logo" width={40} height={40} className="object-contain" />
            </div>
            <div>
              <p className="font-bold text-foreground">Estate Manager</p>
              <p className="text-xs text-muted-foreground">Gated Community Platform</p>
            </div>
          </div>

          <Card className="shadow-elevated border-border">
            <CardHeader className="pb-4">
              <CardTitle className="text-2xl">
                {activeTab === 'login' ? 'Welcome back' : 'Create account'}
              </CardTitle>
              <CardDescription>
                {activeTab === 'login' ? 'Sign in to your Estate Manager portal' : 'Register for Estate Manager'}
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Tabs value={activeTab} onValueChange={(v) => setActiveTab(v as 'login' | 'register')}>
                <TabsList className="w-full mb-6">
                  <TabsTrigger value="login" className="flex-1">Sign In</TabsTrigger>
                  <TabsTrigger value="register" className="flex-1">Register</TabsTrigger>
                </TabsList>

                <AnimatePresence mode="wait">
                  <motion.div
                    key={activeTab}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -8 }}
                    transition={{ duration: 0.2 }}
                  >
                    <TabsContent value="login" forceMount className={activeTab !== 'login' ? 'hidden' : ''}>
                      <LoginForm />
                    </TabsContent>
                    <TabsContent value="register" forceMount className={activeTab !== 'register' ? 'hidden' : ''}>
                      <RegisterForm onSuccess={() => setActiveTab('login')} />
                    </TabsContent>
                  </motion.div>
                </AnimatePresence>
              </Tabs>

              <Separator className="my-4" />
              <p className="text-center text-xs text-muted-foreground">
                {activeTab === 'login' ? (
                  <>Don&apos;t have an account?{' '}
                    <button onClick={() => setActiveTab('register')} className="text-accent font-semibold hover:underline">
                      Register
                    </button>
                  </>
                ) : (
                  <>Already have an account?{' '}
                    <button onClick={() => setActiveTab('login')} className="text-accent font-semibold hover:underline">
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
