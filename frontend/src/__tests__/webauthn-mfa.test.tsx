import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import { MfaChallenge } from '@/components/auth/MfaChallenge';
import { authApi } from '@/lib/api/auth';
import { base64urlToUint8Array, bufferToBase64url } from '@/lib/webauthn';

jest.mock('@/lib/api/auth', () => ({
  authApi: {
    verifyMfaLogin: jest.fn(),
    webauthnLoginOptions: jest.fn(),
    webauthnLoginVerify: jest.fn(),
  },
}));

describe('WebAuthn / Passkey MFA flow', () => {
  it('roundtrips base64url buffers accurately', () => {
    const raw = new Uint8Array([1, 2, 3, 250, 255]).buffer;
    const encoded = bufferToBase64url(raw);
    const decoded = base64urlToUint8Array(encoded);
    expect(Array.from(decoded)).toEqual([1, 2, 3, 250, 255]);
  });

  it('authenticates via Passkey when WebAuthn is available', async () => {
    const getCredMock = jest.fn().mockResolvedValue({
      id: 'cred-1',
      rawId: new Uint8Array([1, 2, 3]).buffer,
      type: 'public-key',
      response: {
        authenticatorData: new Uint8Array([4, 5]).buffer,
        clientDataJSON: new Uint8Array([6, 7]).buffer,
        signature: new Uint8Array([8, 9]).buffer,
        userHandle: null,
      },
    });
    Object.defineProperty(window, 'PublicKeyCredential', {
      value: function PublicKeyCredential() {},
      configurable: true,
    });
    Object.defineProperty(navigator, 'credentials', {
      value: { get: getCredMock },
      configurable: true,
    });

    (authApi.webauthnLoginOptions as jest.Mock).mockResolvedValue({
      challenge: 'AQID',
      rpId: 'localhost',
      allowCredentials: [{ id: 'cred-1', type: 'public-key' }],
    });
    (authApi.webauthnLoginVerify as jest.Mock).mockResolvedValue({
      access_token: 'acc-passkey',
      refresh_token: 'ref-passkey',
    });

    const onSuccess = jest.fn();
    render(<MfaChallenge mfaToken="mfa-tok" onSuccess={onSuccess} />);

    fireEvent.click(screen.getByText('Verify with Passkey / Security Key'));
    await waitFor(() => {
      expect(onSuccess).toHaveBeenCalledTimes(1);
    });
    expect(authApi.webauthnLoginVerify).toHaveBeenCalled();
  });
});
