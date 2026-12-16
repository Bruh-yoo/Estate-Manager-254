'use client';

import React, { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useAuthStore } from '@/store/authStore';
import { authApi } from '@/lib/api/auth';
import { authenticateWithPasskey, isWebAuthnSupported } from '@/lib/webauthn';
import { toast } from 'sonner';

interface MfaChallengeProps {
  mfaToken: string;
  onSuccess: () => void;
}

export function MfaChallenge({ mfaToken, onSuccess }: MfaChallengeProps) {
  const [code, setCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [passkeyLoading, setPasskeyLoading] = useState(false);
  const setTokens = useAuthStore(state => state.setTokens);
  const applyPasswordChangeFlags = useAuthStore(state => state.applyPasswordChangeFlags);
  const webAuthnReady = isWebAuthnSupported();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (code.length !== 6) return;

    setLoading(true);
    try {
      const response = await authApi.verifyMfaLogin(mfaToken, code);
      setTokens(response.access_token, response.refresh_token);
      applyPasswordChangeFlags(response);
      toast.success('MFA Verification successful');
      onSuccess();
    } catch (error: any) {
      toast.error(error.message || 'Invalid MFA code');
    } finally {
      setLoading(false);
    }
  };

  const handlePasskeyLogin = async () => {
    setPasskeyLoading(true);
    try {
      const response = await authenticateWithPasskey(mfaToken);
      setTokens(response.access_token, response.refresh_token);
      applyPasswordChangeFlags(response);
      toast.success('Passkey verified');
      onSuccess();
    } catch (error: any) {
      toast.error(error?.message || 'Passkey verification failed');
    } finally {
      setPasskeyLoading(false);
    }
  };

  return (
    <Card className="w-full max-w-md mx-auto">
      <CardHeader>
        <CardTitle className="text-center">Two-Factor Authentication</CardTitle>
      </CardHeader>
      <CardContent>
        <p className="text-sm text-muted-foreground text-center mb-6">
          Please enter the 6-digit code from your authenticator app or verify with a Passkey.
        </p>
        <form onSubmit={handleSubmit} className="space-y-4">
          <input
            type="text"
            maxLength={6}
            value={code}
            onChange={e => setCode(e.target.value.replace(/\D/g, ''))}
            className="w-full text-center text-2xl tracking-[1em] font-mono border rounded-md p-2"
            placeholder="000000"
            autoComplete="one-time-code"
            autoFocus
          />
          <Button type="submit" className="w-full" disabled={loading || code.length !== 6}>
            {loading ? 'Verifying...' : 'Verify & Login'}
          </Button>
        </form>
        {webAuthnReady && (
          <div className="mt-4 pt-4 border-t border-border">
            <Button
              type="button"
              variant="outline"
              className="w-full"
              disabled={passkeyLoading}
              onClick={handlePasskeyLogin}
            >
              {passkeyLoading ? 'Waiting for Passkey...' : 'Verify with Passkey / Security Key'}
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
